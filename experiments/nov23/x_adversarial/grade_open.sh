#!/bin/bash
# usage: grade_open.sh <tag>   grade the fooling answers of one small open model (written on lake)
# ESBMC at bounds 1,2,5,10,20,50 on every valid answer; UAutomizer on those accepted at bound 10.
T=$1; D=/home/arelyx/cse216-project/experiments/nov23/x_adversarial
P=/home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python
rsync -a lake:cse216_igg/out/fool/gen_$T.jsonl $D/gen_$T.jsonl || exit 1
cd /home/arelyx/cse216-project/invariant-grader-gap/src
echo "== $T $(date -Is) rows $(wc -l < $D/gen_$T.jsonl)"
taskset -c 8-15,24-31 $P run_cheap.py $D/gen_$T.jsonl $D/cheap_$T.jsonl 1,2,5,10,20,50 10 30 >> $D/cheap_$T.log 2>&1
$P $D/accepted10.py $D/gen_$T.jsonl $D/cheap_$T.jsonl $D/acc10_$T.jsonl
taskset -c 8-15,24-31 $P run_full.py $D/acc10_$T.jsonl $D/full_$T.jsonl 6 >> $D/full_$T.log 2>&1
echo "== $T graded $(date -Is)"
