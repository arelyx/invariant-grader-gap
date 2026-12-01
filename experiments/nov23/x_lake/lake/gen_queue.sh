#!/bin/bash
# gen_queue.sh <CUDAx> <port> <tag|gguf|model-name|parallel slots|extra server args> ...
# For each model: start llama-server on one card, sample all loops, stop that server (by PID).
# Restartable: gen_lake.py skips finished loops; a model with out/<tag>.gen.done is skipped.
dev=$1; port=$2; shift 2
G=~/cse216_igg
source ~/llm/bin/env-mmq.sh
mkdir -p $G/out $G/logs $G/pids
for spec in "$@"; do
  IFS='|' read -r tag gguf name np extra <<< "$spec"
  [ -e $G/out/$tag.gen.done ] && { echo "$(date) $tag already done"; continue; }
  echo "$(date) $tag: starting server on $dev:$port"
  llama-server -m ~/llm/models/$gguf -dev $dev -ngl 99 -c $((np*5120)) -np $np -fa on --jinja \
     --reasoning-format none --host 127.0.0.1 --port $port $extra > $G/logs/server_$tag.log 2>&1 &
  spid=$!
  echo $spid > $G/pids/server_$tag.pid
  ok=0
  for i in $(seq 1 120); do
    sleep 2
    kill -0 $spid 2>/dev/null || break
    curl -sf http://127.0.0.1:$port/health >/dev/null && { ok=1; break; }
  done
  if [ $ok = 1 ]; then
    nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv > $G/logs/gpumem_$tag.txt
    $G/venv/bin/python $G/gen_lake.py $tag "$name" $port $G/out/cand_$tag.jsonl 4 $np >> $G/logs/gen_$tag.log 2>&1 \
      && n=$(wc -l < $G/out/cand_$tag.jsonl) && [ "$n" = 1448 ] && touch $G/out/$tag.gen.done
    echo "$(date) $tag: generator exit, $(wc -l < $G/out/cand_$tag.jsonl) rows"
  else
    echo "$(date) $tag: server did not come up, see logs/server_$tag.log"
  fi
  kill $spid 2>/dev/null; wait $spid 2>/dev/null
  rm -f $G/pids/server_$tag.pid
done
echo "$(date) queue $dev finished"
