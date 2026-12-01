"""Task A step 2 helper: re-run 32-bit ESBMC at the smallest rejecting bound with overflow checks
on, to list every arithmetic overflow ESBMC can reach (signed and unsigned), with line numbers."""
import json
import re

from common import esbmc

res = []
for l in open("task_a.jsonl"):
    r = json.loads(l)
    d = f"raw_a/{r['n']:02d}"
    q = open(f"{d}/query.c").read()
    o = esbmc(q, r["cex_k"], ("--overflow-check", "--unsigned-overflow-check", "--multi-property"),
              60, keep=f"{d}/esbmc_32_ovf_k{r['cex_k']}.txt")
    txt = open(f"{d}/esbmc_32_ovf_k{r['cex_k']}.txt").read()
    failed = sorted(set(re.findall(r"FAILED\s+\[([^\]]+)\]\s+line (\d+)\s+(.*)", txt)))
    res.append({"n": r["n"], "verdict": o["verdict"], "failed": failed})
    print(r["n"], o["verdict"], o["seconds"], failed, flush=True)
json.dump(res, open("task_a_ovf.json", "w"), indent=1)
