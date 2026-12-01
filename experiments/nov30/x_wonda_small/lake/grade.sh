#!/bin/bash
# grade.sh : rounds while generation runs. Each round: snapshot the complete answer rows; ESBMC at six
# bounds on every valid answer (repo run_cheap.py, 30 s); UAutomizer (repo run_full.py, 30 s easy /
# 120 s hard) on the answers ESBMC accepts at bound 10. After the last round: UAutomizer on the rest.
G=~/cse216_igg; W=$G/wonda_small; export PATH=$G/bin:$PATH; cd $G/invariant-grader-gap/src; tag=wonda06_f16
echo $$ > $W/pids/grade.pid
snap() { python3 -c "
import json,sys
with open(sys.argv[2],'w') as o:
    for l in open(sys.argv[1]):
        try: json.loads(l); o.write(l)
        except Exception: pass" $W/out/cand_$tag.jsonl $W/out/snap_$tag.jsonl; }
while true; do
  [ -e $W/out/cand_$tag.jsonl ] || { sleep 10; continue; }
  final=0; [ -e $W/out/$tag.gen.done ] && final=1
  cw=5; fw=6; [ $final = 1 ] && { cw=10; fw=10; }
  snap; echo "$(date) round start, $(wc -l < $W/out/snap_$tag.jsonl) rows, final=$final"
  $G/venv/bin/python run_cheap.py $W/out/snap_$tag.jsonl $W/out/cheap_$tag.jsonl 1,2,5,10,20,50 $cw 30 >> $W/logs/cheap.log 2>&1
  python3 -c "
import json,sys
acc=set()
for l in open(sys.argv[2]):
    r=json.loads(l)
    if r['k']==10 and r['verdict']=='ACCEPT': acc.add(r['cid'])
with open(sys.argv[3],'w') as o:
    for l in open(sys.argv[1]):
        if json.loads(l)['cid'] in acc: o.write(l)" $W/out/snap_$tag.jsonl $W/out/cheap_$tag.jsonl $W/out/acc10_$tag.jsonl
  echo "$(date) UAutomizer on accepted-at-10: $(wc -l < $W/out/acc10_$tag.jsonl) answers so far"
  $G/venv/bin/python run_full.py $W/out/acc10_$tag.jsonl $W/out/full_$tag.jsonl $fw >> $W/logs/full.log 2>&1 &
  echo $! > $W/pids/full.pid; wait $!
  [ $final = 1 ] && break; sleep 5
done
touch $W/out/$tag.cheap.done $W/out/$tag.full_acc10.done; echo "$(date) cheap done, full on accepted-at-10 done"
$G/venv/bin/python run_full.py $W/out/snap_$tag.jsonl $W/out/full_$tag.jsonl 10 >> $W/logs/full.log 2>&1 &
echo $! > $W/pids/full.pid; wait $!
touch $W/out/$tag.full.done; echo "$(date) full done"; rm -f $W/pids/grade.pid $W/pids/full.pid
