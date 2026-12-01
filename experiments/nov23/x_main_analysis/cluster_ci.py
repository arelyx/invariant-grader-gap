"""How sure are we of the false-accept rates when mistakes cluster on a few programs?

The repo's intervals (Wilson) treat every invariant as independent. They are not: the 27
wrong invariants accepted at bound 10 sit on a handful of programs. Here we resample whole
programs (and, separately, whole loops) with replacement and recompute the rate each time.
"""
import random
from collections import Counter, defaultdict
from load import rows, BOUNDS

R = rows()
wrong = [r for r in R if r["full"] == "wrong"]
print("graded", len(R), "wrong", len(wrong))


def rate(rs, k):
    return sum(r["cheap"][k] == "ACCEPT" for r in rs), len(rs)


def boot(unit, k, reps=5000, seed=0):
    groups = defaultdict(list)
    for r in wrong:
        groups[r[unit]].append(r)
    keys = sorted(groups)
    rnd = random.Random(seed)
    vals = []
    for _ in range(reps):
        x = n = 0
        for g in (rnd.choice(keys) for _ in keys):
            a, b = rate(groups[g], k)
            x += a; n += b
        vals.append(x / n)
    vals.sort()
    return vals[int(0.025 * reps)], vals[int(0.975 * reps)]


for k in BOUNDS:
    x, n = rate(wrong, k)
    acc = [r for r in wrong if r["cheap"][k] == "ACCEPT"]
    files, loops = Counter(r["file"] for r in acc), Counter(r["instance"] for r in acc)
    lo_f, hi_f = boot("file", k)
    lo_l, hi_l = boot("instance", k)
    top = sum(c for _, c in files.most_common(3))
    print(f"bound {k}: {x}/{n} = {100*x/n:.1f}%  | on {len(files)} programs, {len(loops)} loops; "
          f"top 3 programs hold {top} | 95% interval resampling programs {100*lo_f:.1f}-{100*hi_f:.1f}, "
          f"resampling loops {100*lo_l:.1f}-{100*hi_l:.1f}")
print("wrong invariants come from", len({r['file'] for r in wrong}), "programs and",
      len({r['instance'] for r in wrong}), "loops")
