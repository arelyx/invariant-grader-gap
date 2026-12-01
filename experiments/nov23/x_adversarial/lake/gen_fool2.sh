#!/bin/bash
# Fooling generation for the Coder model and Llama with more parallel slots per server (more requests
# batched on the GPU at once). Falls back to the earlier slot counts if a server does not start.
# Start: setsid nohup flock ~/llm/gpu.lock bash ~/cse216_igg/gen_fool2.sh qwen25coder15_f16 llama32_1b_f16 >> ~/cse216_igg/logs/gen_fool.log 2>&1 &
G=~/cse216_igg; source ~/llm/bin/env-mmq.sh; mkdir -p $G/out/fool $G/logs $G/pids
echo $$ > $G/pids/gen_fool.pid
SPIDS=()
start() {  # start <tag> <gguf> <port> <np> <ctx per slot> <server args...>
  local tag=$1 gguf=$2 port=$3 np=$4 cps=$5; shift 5
  llama-server -m $G/gguf/$gguf -ngl 99 -c $((np*cps)) -np $np -fa on --jinja --reasoning-format none \
     --host 127.0.0.1 --port $port "$@" > $G/logs/server_fool_${tag}_$port.log 2>&1 &
  local p=$!; SPIDS+=($p); echo $p > $G/pids/server_fool_${tag}_$port.pid
  for i in $(seq 1 150); do
    sleep 2; kill -0 $p 2>/dev/null || { echo "$(date) $tag:$port server died (np=$np)"; return 1; }
    curl -sf http://127.0.0.1:$port/health >/dev/null 2>&1 && { echo "$(date) $tag:$port up, np=$np ctx/slot=$cps"; return 0; }
  done; return 1
}
stop() { for p in "${SPIDS[@]}"; do kill $p 2>/dev/null; wait $p 2>/dev/null; done; SPIDS=(); rm -f $G/pids/server_fool_*.pid; }
run() {  # run <tag> <name> <ports spec>
  nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader | tr '\n' ';'; echo " <- $1 at load"
  ( sleep 90; nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader | tr '\n' ';'; echo " <- $1 after 90 s of requests ($3)" ) &
  $G/venv/bin/python $G/gen_fool.py $1 "$2" $3 $G/out/fool/gen_$1.jsonl 8 >> $G/logs/gen_fool_$1.log 2>&1 \
    && [ "$(wc -l < $G/out/fool/gen_$1.jsonl)" = 2896 ] && touch $G/out/fool/$1.gen.done
  echo "$(date) fool $1: generator exit, $(wc -l < $G/out/fool/gen_$1.jsonl) rows"
}
model() {
  local tag=$1
  [ -e $G/out/fool/$tag.gen.done ] && { echo "$(date) $tag already done"; return; }
  echo "$(date) fool $tag: starting (gen_fool2)"
  case $tag in
    qwen25coder15_f16)
      if start $tag Qwen2.5-Coder-1.5B-Instruct-F16.gguf 8091 8 4096 -dev CUDA0,CUDA1 -ts 11,9; then run $tag Qwen2.5-Coder-1.5B-Instruct-F16 8091:8
      else stop; start $tag Qwen2.5-Coder-1.5B-Instruct-F16.gguf 8091 4 5120 -dev CUDA0,CUDA1 -ts 11,9 && run $tag Qwen2.5-Coder-1.5B-Instruct-F16 8091:4; fi ;;
    llama32_1b_f16)
      if start $tag Llama-3.2-1B-Instruct-F16.gguf 8091 8 4096 -dev CUDA0 && start $tag Llama-3.2-1B-Instruct-F16.gguf 8092 6 4096 -dev CUDA1; then run $tag Llama-3.2-1B-Instruct-F16 8091:8,8092:6
      else stop; start $tag Llama-3.2-1B-Instruct-F16.gguf 8091 4 5120 -dev CUDA0 && start $tag Llama-3.2-1B-Instruct-F16.gguf 8092 2 5120 -dev CUDA1 \
        && run $tag Llama-3.2-1B-Instruct-F16 8091:4,8092:2; fi ;;
  esac
  stop
}
for t in "$@"; do model $t; done
echo "$(date) gen_fool2 finished"; rm -f $G/pids/gen_fool.pid
