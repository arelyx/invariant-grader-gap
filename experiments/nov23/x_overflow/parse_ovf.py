"""Parse the overflow-check runs of task_a_ovf.py. Line numbers are shifted back by the 3-line
NULL prelude so they refer to raw_a/<n>/query.c."""
import glob
import json
import re

out = []
for d in sorted(glob.glob("raw_a/[0-9][0-9]")):
    f = glob.glob(d + "/esbmc_32_ovf_k*.txt")[0]
    txt = open(f).read()
    q = open(d + "/query.c").read().splitlines()
    failed = []
    for name, line, what in re.findall(r"FAILED\s+\[([^\]]+)\]\s+line\s+(\d+)\s+(.*)", txt):
        if "pthread" in name:
            continue
        ln = int(line) - 3
        failed.append({"claim": name, "query_line": ln, "what": what.strip(), "code": q[ln - 1].strip()})
    exprs = sorted(set(re.findall(r"!overflow\(.*\)|!unsigned_overflow.*", txt)))
    out.append({"n": int(d[-2:]), "failed": failed, "overflow_exprs": exprs})
    print(d, [(x["query_line"], x["what"], x["code"][:90]) for x in failed if "overflow" in x["what"]], exprs)
json.dump(out, open("task_a_ovf.json", "w"), indent=1)
