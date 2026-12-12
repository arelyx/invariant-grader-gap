#!/bin/bash
# bounded reading C on all pairs, then C2 on the random 500; 10 ESBMC processes on the 16 allowed threads
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)  # repository root
cd $IGG_REPO/experiments/nov23/x_loopinv_form
PY=$IGG_REPO/.venv/bin/python
for s in Cu C2; do
  echo "=== $s start $(date -Is)"
  taskset -c 8-15,24-31 $PY src/batch.py $s 10
  echo "=== $s end $(date -Is)"
done
