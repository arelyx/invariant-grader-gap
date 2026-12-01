# k-induction (k50) joined with UAutomizer and bounded check

Samples graded by UAutomizer and bounded check: 3935; distinct pairs: 2846; distinct pairs with a k-induction result: 2846.

## k-induction outcome vs UAutomizer, per sample (n=3935)

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 931 | 0 | 56 | 987 |
| violation | 34 | 1992 | 54 | 2080 |
| unknown | 108 | 0 | 0 | 108 |
| timeout | 555 | 24 | 102 | 681 |
| error | 0 | 0 | 79 | 79 |
| total | 1628 | 2016 | 291 | 3935 |

## k-induction outcome vs UAutomizer, per distinct pair (n=2846)

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 565 | 0 | 41 | 606 |
| violation | 20 | 1695 | 43 | 1758 |
| unknown | 53 | 0 | 0 | 53 |
| timeout | 282 | 18 | 59 | 359 |
| error | 0 | 0 | 70 | 70 |
| total | 920 | 1713 | 213 | 2846 |

## Concluding step (per distinct pair)

| outcome | step | count |
|---|---|---|
| error | None | 70 |
| proved | forward condition | 512 |
| proved | inductive step | 94 |
| timeout | base case | 219 |
| timeout | forward condition | 80 |
| timeout | inductive step | 60 |
| unknown | inductive step | 53 |
| violation | base case | 1758 |

k at which proofs concluded (distinct pairs): {2: 317, 3: 66, 4: 42, 5: 52, 6: 47, 7: 18, 8: 4, 9: 7, 10: 6, 11: 7, 12: 6, 21: 7, 22: 8, 24: 19}

Pairs where ESBMC printed 'Disabling inductive step' (loop writes through a pointer): 229 of 2846; by (outcome, UAutomizer): {('violation', 'wrong'): 119, ('violation', 'no answer'): 14, ('timeout', 'proved'): 60, ('timeout', 'no answer'): 19, ('timeout', 'wrong'): 17}

## Wrong invariants (UAutomizer FALSE) that k-induction proved: 0 distinct pairs, 0 samples


## UAutomizer-proved invariants, per sample (n=1628): k-induction vs bounded check at bound 10

| k-induction \ bounded@10 | ACCEPT | REJECT | TIMEOUT | ERROR | total |
|---|---|---|---|---|---|
| proved | 927 | 0 | 4 | 0 | 931 |
| violation | 0 | 34 | 0 | 0 | 34 |
| unknown | 108 | 0 | 0 | 0 | 108 |
| timeout | 350 | 0 | 205 | 0 | 555 |
| total | 1385 | 34 | 209 | 0 | 1628 |

## UAutomizer-proved invariants, per distinct pair (n=920): k-induction vs bounded check at bound 10

| k-induction \ bounded@10 | ACCEPT | REJECT | TIMEOUT | ERROR | total |
|---|---|---|---|---|---|
| proved | 563 | 0 | 2 | 0 | 565 |
| violation | 0 | 20 | 0 | 0 | 20 |
| unknown | 53 | 0 | 0 | 0 | 53 |
| timeout | 166 | 0 | 116 | 0 | 282 |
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
| k-induction k50 | 2846 | 0.64 | 5.19 | 30.05 | 31.2 |
| bounded@10, pairs where k=10 actually ran | 1106 | 0.36 | 3.22 | 10.47 | 30.48 |
| bounded@10, carried rows counted as 0 s | 2846 | 0.0 | 1.25 | 1.32 | 30.48 |
| k-induction k50, same pairs where bounded k=10 actually ran | 1106 | 1.21 | 9.71 | 30.09 | 31.2 |

k-induction seconds by outcome (distinct pairs): proved: median 0.78 (n=606), violation: median 0.54 (n=1758), unknown: median 16.3 (n=53), timeout: median 30.08 (n=359), error: median 0.06 (n=70)

## Picking one of 8 samples per loop (batch w4b8, 362 loops; good = UAutomizer proves the pick)

- first sample: 168/362
- first sample the bounded check accepts at bound 10, else first sample: 253/362
- first sample the bounded check accepts at bound 10, else first it does not reject (timeout/error), else first sample: 263/362
- first sample k-induction proves, else first it does not refute (unknown/timeout/error), else first sample: 263/362
- same, but 'does not refute' counts only 'unknown' (not timeout/error): 242/362
- first k-induction proof, else first bounded@10 accept, else first sample: 255/362
- loops where at least one sample is k-induction proved: 172/362
- best possible (any sample UAutomizer-proved): 277/362

