from common import *
from collections import Counter
cands, full, cheap, inst = load_repo()
pairs = {}
for c in cands:
    if not c["valid"]: continue
    if full_of(c, full) != "TRUE": continue
    pairs.setdefault((c["instance"], c["invariant"]), []).append(c)
print("proved distinct pairs", len(pairs))
# also all proved pairs with both graders (analyze.py requirement)
both = {k for k, v in pairs.items() if any(len(cheap.get(c["cid"], {})) == 6 for c in v)}
print("proved pairs with all 6 cheap verdicts", len(both))
rej = {k for k, v in pairs.items() if any("REJECT" in cheap.get(c["cid"], {}).values() for c in v)}
print("proved pairs with an ESBMC REJECT", len(rej))
json.dump([list(k) for k in sorted(rej)], open(HERE/"excluded_esbmc_reject.json","w"), indent=0)
