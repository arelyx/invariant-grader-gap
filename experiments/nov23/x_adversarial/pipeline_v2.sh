#!/bin/bash
# usage: pipeline.sh <tag> <gen pid>   repeatedly grade new answers until generation has finished
T=$1; GP=$2; D=/home/arelyx/cse216-project/experiments/nov23/x_adversarial
P=/home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python
cd /home/arelyx/cse216-project/invariant-grader-gap/src
while true; do
  fin=0; kill -0 $GP 2>/dev/null || fin=1
  n=$(wc -l < $D/gen_$T.jsonl); head -n $((n-1+fin)) $D/gen_$T.jsonl > $D/scratch/snap_$T.jsonl
  while [ $(free -g | awk '/Mem/{print $7}') -lt 4 ]; do sleep 30; done
  $P run_cheap.py $D/scratch/snap_$T.jsonl $D/cheap_$T.jsonl 10,20,50 4 30 >> $D/cheap_$T.log 2>&1
  $P $D/accepted10.py $D/gen_$T.jsonl $D/cheap_$T.jsonl $D/acc10_$T.jsonl
  while [ -n "$WAITPID" ] && kill -0 $WAITPID 2>/dev/null; do sleep 10; done
  $P run_full.py $D/acc10_$T.jsonl $D/full_$T.jsonl 6 >> $D/full_$T.log 2>&1
  [ $fin = 1 ] && break
  sleep 5
done
echo PIPELINE_DONE
