#!/bin/bash
# Run under: setsid nohup flock -n ~/llm/gpu.lock bash ~/cse216_igg/gen_new.sh >> ~/cse216_igg/logs/gen_new.log 2>&1 &
# F16 models, one after another, 8 samples per loop. Holds ~/llm/gpu.lock throughout.
# Restartable: finished loops are skipped; a model with out/<tag>.gen.done is skipped.
G=~/cse216_igg; source ~/llm/bin/env-mmq.sh; mkdir -p $G/out $G/logs $G/pids
echo $$ > $G/pids/gen_new.pid
SPIDS=()
start() {  # start <tag> <gguf> <port> <np> <server args...>
  local tag=$1 gguf=$2 port=$3 np=$4; shift 4
  until [ -e $G/gguf/$gguf ]; do sleep 30; done   # GGUF may still be on its way from insight
  llama-server -m $G/gguf/$gguf -ngl 99 -c $((np*5120)) -np $np -fa on --jinja --reasoning-format none \
     --host 127.0.0.1 --port $port "$@" > $G/logs/server_${tag}_$port.log 2>&1 &
  local p=$!; SPIDS+=($p); echo $p > $G/pids/server_${tag}_$port.pid
  for i in $(seq 1 150); do
    sleep 2; kill -0 $p 2>/dev/null || { echo "$(date) $tag:$port server died"; return 1; }
    curl -sf http://127.0.0.1:$port/health >/dev/null 2>&1 && return 0
  done; return 1
}
stop() { for p in "${SPIDS[@]}"; do kill $p 2>/dev/null; wait $p 2>/dev/null; done; SPIDS=(); rm -f $G/pids/server_*.pid; }
run() {  # run <tag> <name> <ports spec>
  local tag=$1 name=$2 ports=$3
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv > $G/logs/gpumem_$tag.txt
  $G/venv/bin/python $G/gen_lake.py $tag "$name" $ports $G/out/cand_$tag.jsonl 8 >> $G/logs/gen_$tag.log 2>&1 \
    && [ "$(wc -l < $G/out/cand_$tag.jsonl)" = 2896 ] && touch $G/out/$tag.gen.done
  echo "$(date) $tag: generator exit, $(wc -l < $G/out/cand_$tag.jsonl) rows"
}
model() {  # model <tag> : start servers, generate, stop
  local tag=$1
  [ -e $G/out/$tag.gen.done ] && { echo "$(date) $tag already done"; return; }
  echo "$(date) $tag: starting"
  case $tag in
    llama32_1b_f16)     # 2.5 GB weights: one full copy per card
      start $tag Llama-3.2-1B-Instruct-F16.gguf 8091 4 -dev CUDA0 && start $tag Llama-3.2-1B-Instruct-F16.gguf 8092 2 -dev CUDA1 \
        && run $tag Llama-3.2-1B-Instruct-F16 8091:4,8092:2 ;;
    qwen25coder15_f16)  # 3.1 GB weights: split over both cards
      start $tag Qwen2.5-Coder-1.5B-Instruct-F16.gguf 8091 4 -dev CUDA0,CUDA1 -ts 11,9 \
        && run $tag Qwen2.5-Coder-1.5B-Instruct-F16 8091:4 ;;
    qwen3_17b_f16)      # 4.1 GB weights: split over both cards
      start $tag Qwen3-1.7B-F16.gguf 8091 2 -dev CUDA0,CUDA1 -ts 11,9 \
        && run $tag Qwen3-1.7B-F16 8091:2 ;;
  esac
  stop
}
for t in "$@"; do model $t; done
echo "$(date) gen_new finished"; rm -f $G/pids/gen_new.pid
