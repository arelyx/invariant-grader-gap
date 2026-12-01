#!/bin/bash
# Run under: setsid nohup flock -n ~/llm/gpu.lock bash ~/cse216_igg/wonda_small/gen.sh >> ~/cse216_igg/wonda_small/logs/gen_sh.log 2>&1 &
# Wonda Qwen3-0.6B (F16), one copy per card, 4 and 3 slots (KV cache for 8 slots did not fit in 4 GB), 8 samples per loop. Holds ~/llm/gpu.lock throughout.
G=~/cse216_igg; W=$G/wonda_small; source ~/llm/bin/env-mmq.sh; mkdir -p $W/out $W/logs $W/pids
tag=wonda06_f16; gguf=$G/gguf/Wonda-Qwen3-0.6B-nt-V2-gt2-e2-F16.gguf
echo $$ > $W/pids/gen.pid
PIDS=()
for spec in "8091 CUDA0 4" "8092 CUDA1 3"; do set -- $spec
  llama-server -m $gguf -ngl 99 -c $(($3*5120)) -np $3 -fa on --jinja --reasoning-format none \
     --host 127.0.0.1 --port $1 -dev $2 > $W/logs/server_$1.log 2>&1 &
  PIDS+=($!); echo $! > $W/pids/server_$1.pid
done
ok=0
for i in $(seq 1 90); do sleep 2
  curl -sf http://127.0.0.1:8091/health >/dev/null 2>&1 && curl -sf http://127.0.0.1:8092/health >/dev/null 2>&1 && { ok=1; break; }
done
echo "$(date) servers ok=$ok"
if [ $ok = 1 ]; then
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv > $W/logs/gpumem.txt
  $G/venv/bin/python $G/gen_lake.py $tag idopinto/Wonda-Qwen3-0.6B-nt-V2-gt2-e2 8091:4,8092:3 $W/out/cand_$tag.jsonl 8 >> $W/logs/gen.log 2>&1
  [ "$(wc -l < $W/out/cand_$tag.jsonl)" = 2896 ] && touch $W/out/$tag.gen.done
  echo "$(date) generator exit, $(wc -l < $W/out/cand_$tag.jsonl) rows"
fi
for p in "${PIDS[@]}"; do kill $p 2>/dev/null; wait $p 2>/dev/null; done; rm -f $W/pids/server_*.pid $W/pids/gen.pid
echo "$(date) gen.sh finished"
