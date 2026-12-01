#!/bin/bash
# grade3.sh: grade2.sh with fewer workers (7 ESBMC; then 7 UAutomizer + 2 ESBMC), after memory ran short at 18:25:
#  A  rounds while generation runs: ESBMC (repo run_cheap.py, 30 s) at bounds 1,2,5,10 on every valid answer
#  B  UAutomizer (repo run_full.py, 30 s easy / 120 s hard) on the answers ESBMC accepts at bound 10
#  C  (in parallel with B) bounds 20 and 50: answers rejected or timed out at 10 get the carried verdict,
#     exactly as run_cheap.py would write it; the others are run for real
#  D  UAutomizer on the remaining answers
G=~/cse216_igg; W=$G/wonda_small; export PATH=$G/bin:$PATH; cd $G/invariant-grader-gap/src; tag=wonda06_f16
echo $$ > $W/pids/grade.pid
snap() { python3 -c "
import json,sys
with open(sys.argv[2],'w') as o:
    for l in open(sys.argv[1]):
        try: json.loads(l); o.write(l)
        except Exception: pass" $W/out/cand_$tag.jsonl $W/out/snap_$tag.jsonl; }
while true; do
  final=0; [ -e $W/out/$tag.gen.done ] && final=1
  cw=7
  snap; echo "$(date) A round start, $(wc -l < $W/out/snap_$tag.jsonl) rows, final=$final"
  $G/venv/bin/python run_cheap.py $W/out/snap_$tag.jsonl $W/out/cheap_$tag.jsonl 1,2,5,10 $cw 30 >> $W/logs/cheap.log 2>&1
  [ $final = 1 ] && break; sleep 3
done
touch $W/out/$tag.cheap10.done; echo "$(date) A done"
python3 - $W/out/snap_$tag.jsonl $W/out/cheap_$tag.jsonl $W/out/acc10_$tag.jsonl $W/out/run2050_$tag.jsonl <<'PY'
import json, sys
snap, cheap, accf, runf = sys.argv[1:5]
rows = {}; have = set()
for l in open(cheap):
    r = json.loads(l); have.add((r["cid"], r["k"]))
    if r["k"] == 10: rows[r["cid"]] = r
add = []
with open(accf, "w") as a, open(runf, "w") as b:
    for l in open(snap):
        c = json.loads(l)
        if not c["valid"]: continue
        r = rows.get(c["cid"])
        if r is None: continue
        if r["verdict"] == "ACCEPT": a.write(l)
        if r["verdict"] in ("REJECT", "TIMEOUT"):
            for k in (20, 50):
                if (c["cid"], k) not in have: add.append({**r, "k": k, "seconds": 0.0, "carried": True})
        else: b.write(l)
with open(cheap, "a") as o:
    for r in add: o.write(json.dumps(r) + "\n")
print("carried rows written:", len(add))
PY
echo "$(date) B start: $(wc -l < $W/out/acc10_$tag.jsonl) answers accepted at 10; C: $(wc -l < $W/out/run2050_$tag.jsonl) answers to run at 20 and 50"
$G/venv/bin/python run_cheap.py $W/out/run2050_$tag.jsonl $W/out/cheap_$tag.jsonl 20,50 2 30 >> $W/logs/cheap2050.log 2>&1 &
echo $! > $W/pids/cheap2050.pid; CP=$!
$G/venv/bin/python run_full.py $W/out/acc10_$tag.jsonl $W/out/full_$tag.jsonl 7 >> $W/logs/full.log 2>&1 &
echo $! > $W/pids/full.pid; wait $!
touch $W/out/$tag.full_acc10.done; echo "$(date) B done"
wait $CP; touch $W/out/$tag.cheap.done; echo "$(date) C done"
$G/venv/bin/python run_full.py $W/out/snap_$tag.jsonl $W/out/full_$tag.jsonl 8 >> $W/logs/full.log 2>&1 &
echo $! > $W/pids/full.pid; wait $!
touch $W/out/$tag.full.done; echo "$(date) D done"; rm -f $W/pids/grade.pid $W/pids/full.pid $W/pids/cheap2050.pid
