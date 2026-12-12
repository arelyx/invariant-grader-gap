#!/usr/bin/env bash
# Serve one model with vLLM, sample N invariants per loop, stop the server.
#
# usage: scripts/gen_batch.sh <tag> [n=8] [gpu fraction=0.85] [loops=all]
#   tag    a tag from models.json (e.g. q06b, wonda06); output goes to runs/<tag>/candidates.jsonl
#          (not data/, so the committed tables never pick up a new run by accident)
#   n      answers per loop (the runs in results/final used 1 or 8)
#   loops  only the first this-many loops, for a quick test
# Needs `scripts/setup.sh --gen` (vLLM in .venv-gen), the model downloaded
# (`make models MODELS=<tag>`) and an NVIDIA GPU. Set VLLM=/path/to/vllm to use another install,
# and VLLM_ARGS="..." for extra server flags (e.g. "--dtype half" on GPUs without bfloat16).
set -euo pipefail
cd "$(dirname "$0")/.."
TAG=${1:?usage: scripts/gen_batch.sh <tag> [n] [gpu fraction] [loops]}
N=${2:-8}; FRAC=${3:-0.85}; LIMIT=${4:-0}
PORT=${PORT:-8123}
VLLM=${VLLM:-.venv-gen/bin/vllm}
[ -x "$VLLM" ] || { echo "no vLLM at $VLLM; run scripts/setup.sh --gen" >&2; exit 1; }
read -r HF REV < <(.venv/bin/python -c "
import json, sys
m = {m['tag']: m for m in json.load(open('models.json'))['models']}.get('$TAG')
sys.exit('unknown tag $TAG; see models.json') if m is None else print(m['hf'], m['revision'])")

mkdir -p "runs/$TAG"
LOG=runs/$TAG/vllm.log
echo "serving $HF@${REV:0:8} on port $PORT (log: $LOG)"
setsid "$VLLM" serve "$HF" --revision "$REV" --port "$PORT" --max-model-len 8192 \
  --gpu-memory-utilization "$FRAC" --served-model-name pilot ${VLLM_ARGS:-} > "$LOG" 2>&1 < /dev/null &
SP=$!
trap 'kill $SP 2>/dev/null; for i in $(seq 1 30); do kill -0 $SP 2>/dev/null || break; sleep 1; done' EXIT
for i in $(seq 1 240); do
  curl -s "localhost:$PORT/v1/models" > /dev/null && break
  kill -0 $SP 2>/dev/null || { echo "vLLM exited; last lines of $LOG:" >&2; tail -20 "$LOG" >&2; exit 1; }
  sleep 5
done
(cd src && PORT=$PORT LIMIT=$LIMIT ../.venv/bin/python generate.py "$TAG" "$HF" "$N" "../runs/$TAG/candidates.jsonl")
echo "next: make grade TAG=$TAG"
