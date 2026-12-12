"""Merge b_rerun.jsonl into the reading-B sample of nov23/x_loopinv_form and recount. AI-drafted."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, collections, sys, random
X = _REPO + "/experiments/nov23/x_loopinv_form"
J = lambda p: [json.loads(l) for l in open(p)]
rr = J("b_rerun.jsonl")
print(len(rr), "reruns:", dict(collections.Counter((x['kind'], x['verdict']) for x in rr)))
print("seconds of the reruns that answered:", sorted(round(x['seconds'], 1) for x in rr if x['verdict'] != 'TIMEOUT'))
new = {(x['kind'], x['instance'], x['invariant']): x['verdict'] for x in rr}
B = [r for r in J(f"{X}/out/B.jsonl") if r['mode'] == 'B']; base = [r for r in J(f"{X}/out/B_baseline.jsonl") if r['mode'] == 'B']
for r in B: r['v2'] = new.get(('marker', r['instance'], r['invariant']), r['verdict'])
bv1 = {r['instance']: r['verdict'] for r in base}
bv = {r['instance']: new.get(('none', r['instance'], ''), r['verdict']) for r in base}
print("candidate runs before:", dict(collections.Counter(r['verdict'] for r in B)), "after:", dict(collections.Counter(r['v2'] for r in B)))
print("no-candidate runs before:", dict(collections.Counter(bv1.values())), "after:", dict(collections.Counter(bv.values())))
for lab, f, g in (("before", lambda r: r['verdict'], bv1), ("after", lambda r: r['v2'], bv)):
    both = [(f(r), g[r['instance'].split('::')[0]]) for r in B]
    ans = [b for b in both if 'TIMEOUT' not in b]
    print(lab, "| both runs answered:", len(ans), "| same verdict:", sum(a == b for a, b in ans), "| pairs:", dict(collections.Counter(both)))
sys.path.insert(0, X + "/src"); import data
inst, rows = data.load(); uniq = data.distinct(rows); keys = sorted(uniq)
rej = [k for k in keys if uniq[k]["A"].get(1) == "REJECT"]
s1 = set(random.Random(0).sample(rej, 300))
for name, sel in (("sample of 300 that our check rejects on trip 1", lambda r: (r['instance'], r['invariant']) in s1), ("sample of 100 proved", lambda r: (r['instance'], r['invariant']) not in s1)):
    rs = [r for r in B if sel(r)]
    print(name, len(rs), "| before", dict(collections.Counter(r['verdict'] for r in rs)), "| after", dict(collections.Counter(r['v2'] for r in rs)))
    w = [r for r in rs if uniq[(r['instance'], r['invariant'])]["full"] == "wrong"]
    print("   UAutomizer-wrong in it:", len(w), "| accepted before", sum(r['verdict'] == 'ACCEPT' for r in w), "| accepted after", sum(r['v2'] == 'ACCEPT' for r in w))
