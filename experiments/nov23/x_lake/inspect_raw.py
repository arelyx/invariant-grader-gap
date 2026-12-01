"""Why answers are invalid, and 20 raw answers per model (random, seed 0, half of them invalid ones if any).
usage: inspect_raw.py <tag>   writes raw20_<tag>.txt"""
import json, random, re, sys
from collections import Counter
t = sys.argv[1]
c = [json.loads(l) for l in open(f"results/cand_{t}.jsonl")]
def why(r):
    if r["valid"]: return "valid"
    raw = r["raw"] or ""
    if r["finish_reason"] == "length": return "out of tokens"
    if not re.search(r"```json\s*(\{.*?\})\s*```", raw, re.S):
        try: json.loads(raw); return "bare JSON but bad marker/content"
        except Exception: return "no parseable ```json``` block"
    if r["invariant"] is None: return "json block without marker/content or bad JSON"
    if r["instance"].split("::")[1] not in raw: return "wrong marker"
    return "content fails syntactic check"
cnt = Counter(why(r) for r in c)
rnd = random.Random(0)
inv = [r for r in c if not r["valid"]]; val = [r for r in c if r["valid"]]
pick = rnd.sample(inv, min(10, len(inv))); pick += rnd.sample(val, 20 - len(pick))
with open(f"raw20_{t}.txt", "w") as f:
    f.write(f"{t}: {len(c)} samples; reasons {dict(cnt)}\n")
    f.write(f"raw containing '<think>': {sum('<think>' in (r['raw'] or '') for r in c)}; non-empty reasoning field: {sum(bool(r.get('reasoning')) for r in c)}\n\n")
    for r in pick:
        f.write(f"=== {r['cid']} valid={r['valid']} finish={r['finish_reason']} tokens={r['completion_tokens']} reason={why(r)}\n{r['raw'][:1500]}\n\n")
print(t, len(c), dict(cnt))
