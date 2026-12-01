#!/bin/bash
# When Qwen3-1.7B's fooling answers are complete, stop the old script (PID given) before it runs the
# other two models with few slots, and start gen_fool2.sh in its place.
G=~/cse216_igg; OLD=$1
until [ -e $G/out/fool/qwen3_17b_f16.gen.done ]; do sleep 2; done
kill $OLD 2>/dev/null
sleep 1
for f in $G/pids/server_fool_*.pid; do [ -e "$f" ] && kill $(cat $f) 2>/dev/null; done
for p in $(pgrep -f "gen_fool.py qwen25coder15_f16"); do kill $p; done
sleep 5; rm -f $G/pids/server_fool_*.pid
echo "$(date) switch: old script stopped, starting gen_fool2" >> $G/logs/gen_fool.log
exec flock ~/llm/gpu.lock bash $G/gen_fool2.sh qwen25coder15_f16 llama32_1b_f16 >> $G/logs/gen_fool.log 2>&1
