# k-induction as the cheap checker (ESBMC 8.6), 23 November

## Question

The bounded check (ESBMC `--unwind 10 --no-unwinding-assertions`) can accept a wrong invariant,
because it only looks at the first 10 trips around each loop. ESBMC's k-induction mode runs three
checks for k = 1, 2, ... up to a cap:

- base case: a bounded check of the first k trips. A violation here is a real counterexample.
- forward condition: the same bounded check plus a check that no run gets past k trips. If both
  pass, every run has been explored and the invariant is proved.
- inductive step: start the loop in an arbitrary state, assume the invariant held for k trips in
  a row, and check that it holds on the next trip. If that passes, the invariant is proved for
  all trips.

If none of these settles it by the cap, ESBMC prints VERIFICATION UNKNOWN. The question is
whether this mode is a better cheap checker for our data: does it avoid accepting wrong
invariants, how many correct ones does it prove, and what does it cost.

## What was run

Command per check (the C file is built exactly as the repo does it: `queries.correctness_query`
on `original_program`, with the NULL prelude from `src/cheap_grader.py`):

    esbmc FILE.c --32 --no-pointer-check --no-bounds-check --no-div-by-zero-check \
          --force-malloc-success --k-induction --max-k-step K

with a 30 s wall clock limit (process group killed at timeout), at most 6 ESBMC processes.

- Pilot: 27 hand-picked pairs (`pilot.py`, raw output and C files in `raw/pilot_k10/`): the 4
  nested_delay_notd2 wrong invariants, 6 pointer-versus-zero pairs (one per program), 9 of the
  20 distinct pairs UAutomizer proved and the bounded check rejects (one per program), 4 random
  UAutomizer-proved and 4 random UAutomizer-wrong (seed 0).
- Full run, max-k 10: all 2,846 valid distinct (loop, invariant) pairs, 2,846 of 2,846 finished.
  `run_kind.py 10 30 kind_k10.jsonl 6`. Output `kind_k10.jsonl` (one line per pair), raw ESBMC
  output gzipped in `raw/k10/<n>.out.gz` (n is the `n` field of the line). Restartable: finished
  pairs are skipped.
- Second run, max-k 50: only on the 466 pairs not settled at max-k 10; see the max-k 50 section for coverage.
- Join and tables: `analyze_kind.py kind_k10.jsonl k10` writes `analysis_k10.md` and `.json`.
  It reuses the loading logic of `src/analyze.py` (same rows: 3,935 samples, 2,846 distinct pairs;
  it reproduces analyze.py's 253/362 for the bounded-check selection rule).
- Audit re-run: `rerun_audit.py` → `rerun_audit.jsonl`.

## How the output is parsed (`common.py: parse`)

Only the final `VERIFICATION ...` line counts:

- `VERIFICATION SUCCESSFUL` → proved. The step comes from the line
  `Solution found by the forward condition; all states are reachable (k = N)` or
  `Solution found by the inductive step (k = N)`.
- `VERIFICATION FAILED` → violation. Always followed by `Bug found (k = N)`; the step is the last
  `Checking base case, k = N` header. In all 1,752 violations the step was the base case.
- `VERIFICATION UNKNOWN` → unknown (`Unable to prove or falsify the program, giving up.`).
- killed at 30 s → timeout. The last `Checking <step>, k = N` header shows where it was.
- no VERIFICATION line → error. All 70 errors are clang parse errors (`ERROR: PARSING ERROR`,
  exit code 6): 65 use undeclared identifiers in the invariant; the other 5 are
  `assert(assert(...))` (the model wrote the assert itself) or `x.data` on a pointer. The bounded check gave ERROR on
  the same 70 pairs and UAutomizer gave no answer on all 70.

Consistency check over the k=10 run: every proved line had exit code 0, every violation exit code
1, every unknown exit code 0, every error exit code 6; every non-timeout, non-error run printed
exactly one VERIFICATION line. So no error can be counted as proved or refuted.

One thing found in the pilot: on programs whose loop writes through a pointer, ESBMC prints
`WARNING: k-induction cannot havoc what a loop writes through a pointer. Disabling inductive step`
and then only runs the base case and forward condition. This is recorded per pair
(`indstep_disabled`), 229 of 2,846 pairs.

## Results (max-k 10, 30 s)

### k-induction outcome against UAutomizer

Per sampled candidate (3,935):

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 868 | 0 | 55 | 923 |
| violation | 34 | 1988 | 52 | 2074 |
| unknown | 458 | 27 | 49 | 534 |
| timeout | 268 | 1 | 56 | 325 |
| error | 0 | 0 | 79 | 79 |
| total | 1628 | 2016 | 291 | 3935 |

Per distinct (loop, invariant) pair (2,846):

| k-induction \ UAutomizer | proved | wrong | no answer | total |
|---|---|---|---|---|
| proved | 518 | 0 | 40 | 558 |
| violation | 20 | 1691 | 41 | 1752 |
| unknown | 235 | 21 | 28 | 284 |
| timeout | 147 | 1 | 34 | 182 |
| error | 0 | 0 | 70 | 70 |
| total | 920 | 1713 | 213 | 2846 |

### Wrong invariants that k-induction proved

None: 0 of 1,713 wrong distinct pairs, 0 of 2,016 wrong samples.

The 21 wrong distinct pairs (27 samples) that the bounded check accepts at bound 10 all came out
as **unknown**, for two different reasons that the raw outputs show:

- 17 pairs on the six linked-list programs (`0 < head`, `0 < end`, `0 < x`, `0 <= x`,
  `0 < x || x == NULL`, `0 <= list`, `0 < bcki`, `0 <= bcki`, `0 <= bcki && 0 <= item`):
  every one printed `Disabling inductive step`; the base case found no violation up to k = 10
  (same as the bounded check) and the forward condition failed because the list loop can run
  longer than 10 trips. k-induction is not deciding the pointer question here; it simply never
  attempts a proof.
- 4 pairs on `nested_delay_notd2_1.c` marker 1 (`st == 0`, `a % 2 == 0 && b % 2 == 0`,
  `0 <= c && c < SIZE`, the long disjunction): the base case found nothing up to k = 10 (the
  violation appears only after more trips; the bounded check first rejects them at bound 50) and
  the inductive step failed at every k ("The inductive step is unable to prove the property").

The one remaining wrong pair, `geo3-ll_unwindbound2_1.c` marker 1,
`y * (z * x - x) == a * (y * z - 1)`, timed out (the bounded check also timed out at every bound).

So k-induction does not accept these wrong invariants, but it does not reject them either: it
returns no answer. A grader that rewards "no violation found" would still reward them.

### Correct invariants (UAutomizer proved), k-induction next to the bounded check at bound 10

Per distinct pair (920 UAutomizer-proved):

| k-induction \ bounded@10 | ACCEPT | REJECT | TIMEOUT | ERROR | total |
|---|---|---|---|---|---|
| proved | 516 | 0 | 2 | 0 | 518 |
| violation | 0 | 20 | 0 | 0 | 20 |
| unknown | 235 | 0 | 0 | 0 | 235 |
| timeout | 31 | 0 | 116 | 0 | 147 |
| total | 782 | 20 | 118 | 0 | 920 |

Per sample (1,628 UAutomizer-proved): k-induction proved 868, violation 34, unknown 458, timeout
268; bounded@10 accepted 1,385, rejected 34, timed out 209. (Full table in `analysis_k10.md`.)

- k-induction proves 518 of 920 (56.3%) correct distinct pairs. The bounded check "accepts" 782
  of 920 but proves none of them.
- The 20 pairs (34 samples) where UAutomizer proves and ESBMC finds a violation are the same 20
  under both modes; k-induction finds the violation in the base case at k = 1 or 2, i.e. the
  same bounded counterexample. k-induction does not remove this disagreement (it uses the same
  32-bit arithmetic).
- 31 correct pairs that the bounded check accepts at bound 10 time out under k-induction, and
  2 that time out in the bounded check are proved by k-induction.

Where the proofs come from (distinct pairs, all 558 proofs):

- 464 by the forward condition, i.e. ESBMC unrolled the program completely within k ≤ 10 trips.
  452 of these 464 are in files named `_unwindboundN` or `_valueboundN` (a counter stops the loop,
  or the inputs are assumed to be at most N, so the loop is short). This is the bounded check
  with unwinding assertions switched on, which is a real proof when the program is that short.
- 94 by the inductive step, all at k = 2 in ESBMC's numbering (the first k the inductive step is
  tried), so these invariants are inductive on their own after one trip.
- Split by file kind, UAutomizer-proved pairs: in files with a bound in the name (241 of the 362
  loops), k-induction proves 452 of 637 pairs; in files with no bound in the name (121 loops),
  it proves 66 of 283 (55 inductive step, 11 forward condition). The 55 inductive-step proofs on
  unbounded programs are mostly simple facts, e.g. `1 <= N`, `i < N`, `c < SIZE`,
  `B == 1 && A == r + q`, `(R-1)*(R-1) < A && A % 2 == 1`.
- Of the 235 correct pairs left unknown, 59 had the inductive step disabled (pointer programs) and
  176 failed the inductive step: the invariant is true but not inductive by itself (it needs other
  facts about the program that the candidate does not state; e.g. `z == 6*n + 6` on
  cohencu-ll_valuebound10_7 / 20_7). UAutomizer proves these because it finds its own helper
  invariants; k-induction in ESBMC does not.

40 distinct pairs where UAutomizer gave no answer (all UAutomizer TIMEOUT) are proved by
k-induction, all but one by the forward condition on `_valuebound` / `_unwindbound` files. These are
proofs under 32-bit arithmetic only; not confirmed by a second tool.

### Time per check (seconds, wall clock, busy shared machine, 6 workers)

| checker | n | median | mean | p90 | max |
|---|---|---|---|---|---|
| k-induction max-k 10, all distinct pairs | 2846 | 0.58 | 3.12 | 6.66 | 30.63 |
| bounded@10, pairs where k = 10 actually ran | 1106 | 0.36 | 3.22 | 10.47 | 30.48 |
| bounded@10, all pairs, carried rows as 0 s | 2846 | 0.00 | 1.25 | 1.32 | 30.48 |
| k-induction max-k 10, the same 1,106 pairs | 1106 | 0.83 | 4.46 | 14.35 | 30.63 |

The bounded-check times are from `results/cheap_*.jsonl`. That runner skipped bound 10 when a
smaller bound had already rejected or timed out ("carried" rows with 0 s), so only 1,106 pairs have
a measured bound-10 time. Those runs were done on a different day with a different worker count,
so the comparison is rough. On the same 1,106 pairs, k-induction takes about 2.3 times longer at
the median and 1.4 times longer at p90. By outcome, k-induction medians: proved 0.68 s,
violation 0.48 s, unknown 2.16 s, timeout 30.06 s, error 0.06 s. 182 of 2,846 pairs (6.4%) timed
out under k-induction; the bounded check at bound 10 timed out on 148 pairs (118 of them correct). The bounded check
rejected exactly 1,752 pairs at bound 10, the same number k-induction refuted.
Most k-induction timeouts (161 of 182) were still in the base case when killed, mostly at
k = 1 to 5, on nonlinear programs (egcd, cohendiv, geo, prod4br).

### Selection among the Wonda model's 8 samples per loop (362 loops)

A pick counts as good if UAutomizer proves it.

| rule | good picks |
|---|---|
| first sample | 168/362 |
| first sample the bounded check accepts at bound 10, else sample 0 (analyze.py) | 253/362 |
| first bounded@10 accept, else first not rejected (timeout/error), else sample 0 | 263/362 |
| first k-induction proof, else first not refuted (unknown/timeout/error), else sample 0 | **263/362** |
| first k-induction proof, else first unknown, else sample 0 | 252/362 |
| first k-induction proof, else first bounded@10 accept, else sample 0 | 255/362 |
| best possible (any sample proved) | 277/362 |

The k-induction rule asked for in the task gets 263, ten more than analyze.py's 253, but the ten
come mostly from the fallback, not from k-induction. The k-induction rule wins on 11 loops and
loses on 1 (brs2f_1, where it fell back to a sample with a parse error). In 10 of the 11 wins no
sample was accepted by the bounded check, so analyze.py fell back to sample 0, which was rejected;
the k-induction rule picked a later sample instead: in 9 of these a sample on which both tools
timed out, and in 1 a k-induction proof. Only one win (nested_delay_notd2_1 marker 2) is a
k-induction proof that beats a bounded-check accept. Giving the bounded-check rule the same fallback ties at 263.
At least one sample was proved by k-induction in 158 of 362 loops.

## Audit

- Raw outputs read by hand: 27 pilot outputs (all lines checked against the parsed outcome), 15
  random from the full run (3 per outcome, seed 1), the 4 errors without a matching "error:"
  pattern, one pointer-program unknown (`Disabling inductive step` line confirmed).
- Re-run 10 pairs from the full run (2 per outcome, seed 3, `rerun_audit.jsonl`): 10 of 10 gave
  the same outcome; the 8 non-timeouts also gave the same step and k.
- Consistency of outcome against exit code and the number of VERIFICATION lines: see the parsing
  section; no mismatches in 2,846.
- Parser fix made during the run: for timeouts the first version did not record the last step
  started (it returned early when no VERIFICATION line was present); the outcome was unaffected,
  and the step for the k = 10 timeouts above was recovered from the raw files. The step string for
  inductive-step proofs carried a "(k = 2)" suffix; normalised in the analysis.

## Answer

On this data k-induction is a better cheap checker in one respect. It never proved a wrong
invariant (0 of 1,713 wrong pairs), and for 558 of 2,846 pairs it gives a real proof instead of
"no violation in 10 trips". The catch is that it mostly declines rather than decides.
Of its 558 proofs, 464 are complete unrollings of short programs (`_unwindbound` and `_valuebound`
files), where it is the bounded check with the loop-exit check left on. On loops with no bound it
proves only 66 of 283 correct pairs, because most correct candidates are not inductive by
themselves. All 21 wrong pairs that slip past the bounded check come back "unknown": the pointer
ones because ESBMC switches off the inductive step for loops that write through pointers, and the
nested_delay ones because their violation lies beyond k = 10. So a reward that pays for "no
violation found" would still pay for them, and a reward that pays only for "proved" would pay
for 518 of the 920 correct pairs and nothing for 402 of them. It does not settle the 20 32-bit
versus unbounded-integer disagreements either, and it costs about two to three times the bounded
check's median time, with timeouts on 6.4% of pairs. For picking one of 8 samples it ties with the
bounded check (263 of 362 each, with the same fallback).

## Second run: max-k 50, 30 s

Coverage. A pair that max-k 10 settled (proved or violation, both at some k <= 10) runs the same
steps k = 1..10 under max-k 50 and stops at the same point. I checked this on the first 383
settled pairs, run in full under max-k 50 before I narrowed the run: 383 of 383 gave the same
outcome, step and k. I then stopped that full run (by PID) and ran max-k 50 only on the 466 pairs
that were unknown or timed out under max-k 10 (`run_kind.py 50 30 kind_k50.jsonl 6 kind_k10.jsonl`;
466 of 466 done). In total `kind_k50.jsonl` has 859 lines, 466 unsettled and 393 settled.
`kind_k50_merged.jsonl` uses the max-k 50 line where one exists and the max-k 10 line otherwise
(marked `carried_from_k10`). Tables: `analysis_k50.md`.

What changed for the 466 unsettled pairs (max-k 10 → max-k 50):

- 48 became proofs (47 UAutomizer-proved, 1 no answer), all by the forward condition at
  k = 11 to 24, all on `_valuebound10/20`, `_unwindbound10/20` or `soft_float` files: the loops
  were short enough to unroll completely in 24 trips. No new inductive-step proof.
- 6 became violations, including the 4 nested_delay_notd2 wrong invariants, refuted in the base
  case at k = 21 (the bounded check first rejects them at bound 50).
- 178 unknown became timeouts (136 UAutomizer-proved, 17 wrong, 25 no answer), and 181 timeouts
  stayed timeouts (48 + 6 + 178 + 181 + 53 = 466).
- 53 stayed unknown (all UAutomizer-proved).
- The 17 pointer-program wrong pairs all became timeouts (the base case or forward condition was
  at k = 11 to 40 when killed), and geo3 still timed out. Still 0 wrong invariants proved.

Per distinct pair against UAutomizer (2,846): proved 606 (565 proved / 0 wrong / 41 no answer),
violation 1,758 (20 / 1,695 / 43), unknown 53 (53 / 0 / 0), timeout 359 (282 / 18 / 59),
error 70 (0 / 0 / 70). Of the 920 correct pairs: 565 proved (was 518), 20 violation, 53 unknown,
282 timeout (was 147).

Time over all 2,846 pairs (settled ones carried from max-k 10): median 0.64 s, mean 5.19 s,
p90 30.05 s; 359 timeouts (12.6%). The median over the 466 re-run pairs is 30.06 s.

Selection: unchanged at 263/362 for "first proof, else first not refuted".

So a larger k helps a little: 47 more correct pairs proved and the nested_delay ones refuted, both
by unrolling further, which a bounded check at a higher bound with unwinding assertions would also
do. But most of the extra work ends in a timeout, and the 30 s limit is hit on 12.6% of pairs.

## Not done / next

- The 40 k-induction proofs where UAutomizer timed out are not confirmed by any second tool.
- Not tried: `--k-induction-parallel`, `--ir` with k-induction (unbounded integers, which might
  remove the 20 disagreements), `--bidirectional`, `--loop-invariant`.
