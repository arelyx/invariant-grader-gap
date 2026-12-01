# k-induction (k10) joined with UAutomizer and bounded check

Samples graded by UAutomizer and bounded check: 3935; distinct pairs: 2846; distinct pairs with a k-induction result: 2846.

## k-induction outcome vs UAutomizer, per sample (n=3935)

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 868 | 0 | 55 | 923 |
| violation | 34 | 1988 | 52 | 2074 |
| unknown | 458 | 27 | 49 | 534 |
| timeout | 268 | 1 | 56 | 325 |
| error | 0 | 0 | 79 | 79 |
| total | 1628 | 2016 | 291 | 3935 |

## k-induction outcome vs UAutomizer, per distinct pair (n=2846)

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 518 | 0 | 40 | 558 |
| violation | 20 | 1691 | 41 | 1752 |
| unknown | 235 | 21 | 28 | 284 |
| timeout | 147 | 1 | 34 | 182 |
| error | 0 | 0 | 70 | 70 |
| total | 920 | 1713 | 213 | 2846 |

## Concluding step (per distinct pair)

| outcome | step | count |
|---|---|---|
| error | None | 70 |
| proved | forward condition | 464 |
| proved | inductive step | 94 |
| timeout | None | 182 |
| unknown | forward condition | 91 |
| unknown | inductive step | 193 |
| violation | base case | 1752 |

k at which proofs concluded (distinct pairs): {2: 317, 3: 66, 4: 42, 5: 52, 6: 47, 7: 17, 8: 4, 9: 7, 10: 6}

Pairs where ESBMC printed 'Disabling inductive step' (loop writes through a pointer): 229 of 2846; by (outcome, UAutomizer): {('violation', 'wrong'): 119, ('violation', 'no answer'): 14, ('unknown', 'proved'): 59, ('timeout', 'proved'): 1, ('timeout', 'no answer'): 4, ('unknown', 'no answer'): 15, ('unknown', 'wrong'): 17}

## Wrong invariants (UAutomizer FALSE) that k-induction proved: 0 distinct pairs, 0 samples


## UAutomizer-proved invariants, per sample (n=1628): k-induction vs bounded check at bound 10

| k-induction \ bounded@10 | ACCEPT | REJECT | TIMEOUT | ERROR | total |
|---|---|---|---|---|---|
| proved | 864 | 0 | 4 | 0 | 868 |
| violation | 0 | 34 | 0 | 0 | 34 |
| unknown | 458 | 0 | 0 | 0 | 458 |
| timeout | 63 | 0 | 205 | 0 | 268 |
| total | 1385 | 34 | 209 | 0 | 1628 |

## UAutomizer-proved invariants, per distinct pair (n=920): k-induction vs bounded check at bound 10

| k-induction \ bounded@10 | ACCEPT | REJECT | TIMEOUT | ERROR | total |
|---|---|---|---|---|---|
| proved | 516 | 0 | 2 | 0 | 518 |
| violation | 0 | 20 | 0 | 0 | 20 |
| unknown | 235 | 0 | 0 | 0 | 235 |
| timeout | 31 | 0 | 116 | 0 | 147 |
| total | 782 | 20 | 118 | 0 | 920 |

UAutomizer-proved pairs where k-induction found a violation: 20 distinct; bounded@10 on them: {'REJECT': 20}

- benchmark46_disjunctive_1.c::INVARIANT_MARKER_1: `(x > 0) || (y > 0) || (z > 0)` (k=2, bmc@10 REJECT)
- benchmark24_conjunctive_1.c::INVARIANT_MARKER_1: `(k + 1) >= (n - i) || (i >= n)` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound1_2.c::INVARIANT_MARKER_1: `a * b == x * y + z` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound1_2.c::INVARIANT_MARKER_1: `x*y + z == a*b` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound1_2.c::INVARIANT_MARKER_1: `z + x*y == a*b` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound1_2.c::INVARIANT_MARKER_1: `z + x*y == a*b && y >= 0` (k=1, bmc@10 REJECT)
- benchmark24_conjunctive_1.c::INVARIANT_MARKER_1: `2*k + i >= n` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound1_1.c::INVARIANT_MARKER_1: `q + a * b * p == x * y` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound1_1.c::INVARIANT_MARKER_1: `(a * b) * p + q == x * y` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound1_1.c::INVARIANT_MARKER_1: `x*y == a*b + q` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound1_1.c::INVARIANT_MARKER_1: `(a * b + q) == x * y` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound1_1.c::INVARIANT_MARKER_1: `x * y == a * b + q` (k=1, bmc@10 REJECT)
- geo3-ll_unwindbound2_1.c::INVARIANT_MARKER_1: `(x * (z - 1)) + a == az * y` (k=1, bmc@10 REJECT)
- cohendiv-ll_unwindbound100_1.c::INVARIANT_MARKER_2: `b == y * a && 2 * b == 2 * y * a` (k=1, bmc@10 REJECT)
- fermat1-ll_2.c::INVARIANT_MARKER_1: `4 * A + 4 * r == u * u - v * v - 2 * u + 2 * v` (k=1, bmc@10 REJECT)
- fermat1-ll_2.c::INVARIANT_MARKER_2: `(4 * A + 4 * r) == (u * u - v * v - 2 * u + 2 * v)` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound5_1.c::INVARIANT_MARKER_1: `(a * b) * p + q == x * y` (k=1, bmc@10 REJECT)
- prod4br-ll_unwindbound5_1.c::INVARIANT_MARKER_1: `(a * b * p) + q == x * y` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound2_3.c::INVARIANT_MARKER_1: `z + x*y == a*b && y >= 0` (k=1, bmc@10 REJECT)
- prodbin-ll_unwindbound2_3.c::INVARIANT_MARKER_1: `z + x*y == a*b && 1 <= b` (k=1, bmc@10 REJECT)

## Seconds per check (distinct pairs, wall clock on a shared machine)

| checker | n | median | mean | p90 | max |
|---|---|---|---|---|---|
| k-induction k10 | 2846 | 0.58 | 3.12 | 6.66 | 30.63 |
| bounded@10, pairs where k=10 actually ran | 1106 | 0.36 | 3.22 | 10.47 | 30.48 |
| bounded@10, carried rows counted as 0 s | 2846 | 0.0 | 1.25 | 1.32 | 30.48 |
| k-induction k10, same pairs where bounded k=10 actually ran | 1106 | 0.83 | 4.46 | 14.35 | 30.63 |

k-induction seconds by outcome (distinct pairs): proved: median 0.68 (n=558), violation: median 0.48 (n=1752), unknown: median 2.16 (n=284), timeout: median 30.06 (n=182), error: median 0.06 (n=70)

## Picking one of 8 samples per loop (batch w4b8, 362 loops; good = UAutomizer proves the pick)

- first sample: 168/362
- first sample the bounded check accepts at bound 10, else first sample: 253/362
- first sample the bounded check accepts at bound 10, else first it does not reject (timeout/error), else first sample: 263/362
- first sample k-induction proves, else first it does not refute (unknown/timeout/error), else first sample: 263/362
- same, but 'does not refute' counts only 'unknown' (not timeout/error): 252/362
- first k-induction proof, else first bounded@10 accept, else first sample: 255/362
- loops where at least one sample is k-induction proved: 158/362
- best possible (any sample UAutomizer-proved): 277/362

