#!/bin/bash
# grade_pipe.sh cheap|full <workers> : grade the models in order, starting while generation is still running.
# Each round grades a snapshot of the complete lines of out/cand_<tag>.jsonl; the repo runners skip what
# is already graded, so rounds only add new work. A model is marked done after a round that started
# when out/<tag>.gen.done already existed.
# cheap: repo run_cheap.py (bounds 1,2,5,10,20,50, 30 s). full: repo run_full.py (30 s easy, 120 s hard),
# then every TIMEOUT once more at double the limit (rerun_timeouts.py).
kind=$1; W=$2
G=~/cse216_igg; export PATH=$G/bin:$PATH; cd $G/invariant-grader-gap/src
echo $$ > $G/pids/grade_$kind.pid
TAGS="llama32_1b_f16 qwen25coder15_f16 qwen3_17b_f16"
until [ -e $G/check/check.ok ]; do sleep 60; done
for t in $TAGS; do
  while [ ! -e $G/out/$t.$kind.done ]; do
    [ -e $G/out/cand_$t.jsonl ] || { sleep 60; continue; }
    final=0; [ -e $G/out/$t.gen.done ] && final=1
    snap=$G/out/snap_${kind}_$t.jsonl
    python3 -c "
import json,sys
with open(sys.argv[2],'w') as o:
    for l in open(sys.argv[1]):
        try: json.loads(l); o.write(l)
        except Exception: pass" $G/out/cand_$t.jsonl $snap
    echo "$(date) $kind $t round start, $(wc -l < $snap) rows, final=$final"
    if [ $kind = cheap ]; then
      $G/venv/bin/python run_cheap.py $snap $G/out/cheap_$t.jsonl 1,2,5,10,20,50 $W 30 >> $G/logs/cheap_$t.log 2>&1 || { sleep 60; continue; }
    else
      $G/venv/bin/python run_full.py $snap $G/out/full_$t.jsonl $W >> $G/logs/full_$t.log 2>&1 || { sleep 60; continue; }
      if [ $final = 1 ]; then
        $G/venv/bin/python $G/rerun_timeouts.py $G/out/full_$t.jsonl $G/out/full2x_$t.jsonl $W >> $G/logs/full2x_$t.log 2>&1 || { sleep 60; continue; }
      fi
    fi
    echo "$(date) $kind $t round end"
    if [ $final = 1 ]; then touch $G/out/$t.$kind.done; else sleep 120; fi
  done
done
echo "$(date) $kind pipeline finished"; rm -f $G/pids/grade_$kind.pid
