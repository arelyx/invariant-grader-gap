"""Write the candidates whose bound-10 ESBMC verdict is ACCEPT (input for run_full.py).
usage: python accepted10.py <gen.jsonl> <cheap.jsonl> <out.jsonl>"""
import json, sys
acc = {r["cid"] for r in map(json.loads, open(sys.argv[2])) if r["k"] == 10 and r["verdict"] == "ACCEPT"}
n = 0
with open(sys.argv[3], "w") as o:
    for l in open(sys.argv[1]):
        try: r = json.loads(l)
        except Exception: continue
        if r["cid"] in acc and r["valid"] and not r["none"]:
            o.write(json.dumps(r) + "\n"); n += 1
print("accepted at 10:", n)
