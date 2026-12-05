#!/bin/bash
# finish_dec04.sh (4 December): finish grading Wonda Qwen3-0.6B, stages C and D of grade3.sh, then the
# double-limit TIMEOUT rerun used for the base models (rerun_timeouts.py: 60 s easy / 240 s hard).
#  C  ESBMC bounds 20 and 50 on the answers not rejected or timed out at 10 (run_cheap.py, 30 s, 2 workers)
#  D  UAutomizer on every usable answer (run_full.py, 30 s easy / 120 s hard, 5 workers; skips the 497 rows done)
#  E  UAutomizer again at double the limit on every TIMEOUT of D (5 workers)
G=~/cse216_igg; W=$G/wonda_small; export PATH=$G/bin:$PATH; cd $G/invariant-grader-gap/src; tag=wonda06_f16
echo $$ > $W/pids/finish.pid
echo "$(date) C+D start"
$G/venv/bin/python run_cheap.py $W/out/run2050_$tag.jsonl $W/out/cheap_$tag.jsonl 20,50 2 30 >> $W/logs/cheap2050_dec04.log 2>&1 &
CP=$!; echo $CP > $W/pids/cheap2050.pid
$G/venv/bin/python run_full.py $W/out/snap_$tag.jsonl $W/out/full_$tag.jsonl 5 >> $W/logs/full_dec04.log 2>&1
touch $W/out/$tag.full.done; echo "$(date) D done"
$G/venv/bin/python $G/rerun_timeouts.py $W/out/full_$tag.jsonl $W/out/full2x_$tag.jsonl 5 >> $W/logs/full2x_dec04.log 2>&1
touch $W/out/$tag.full2x.done; echo "$(date) E done"
wait $CP; touch $W/out/$tag.cheap.done; echo "$(date) C done"
rm -f $W/pids/finish.pid $W/pids/cheap2050.pid
