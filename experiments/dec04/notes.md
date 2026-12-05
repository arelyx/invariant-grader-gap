# 4 December: closing the open measurement items

AI-drafted working notes, not text for the course report.

## 1. Wonda Qwen3-0.6B, grading finished (lake)

Resumed the run of 30 November (`nov30/x_wonda_small`) with `lake/finish_dec04.sh` (copy in this
folder), started 16:14:30:

- UAutomizer (`run_full.py`, 30 s easy / 120 s hard, 5 workers) on every usable answer. It skips the
  497 rows written on 30 November, so 1,914 of 2,382 distinct pairs were run today.
- Then `rerun_timeouts.py` (the script used for the three base models): every TIMEOUT once more at
  60 s / 240 s.
- In parallel, ESBMC bounds 20 and 50 (`run_cheap.py`, 30 s, 2 workers) on the 961 answers that were
  not rejected or timed out at bound 10 (`run2050_wonda06_f16.jsonl`).

Load: lake has 12 threads and its load average was 16 to 18 during the UAutomizer pass, the same
range as when the base models were graded (up to 19). First-pass timeouts are therefore inflated by
load; that is why the double-limit rerun exists.

RESULTS: see section 4.

## 2. 300 s retry of the base models' undecided invariants (insight)

`retry_base_undecided.py`, 8 workers, 300 s per run, output `retry_base.jsonl`, started 16:14.
Input: every usable base-model answer whose verdict is neither TRUE nor FALSE after the main pass and
the 60 s / 240 s rerun: 669 answers, 441 distinct pairs (283 UNKNOWN, 141 TIMEOUT, 17 ERROR before).
Same limit and code path as `nov23/x_undecided/retry_undecided.py` for the 11 November data.

RESULTS: see section 4.

## 3. One script for all final tables and figures

`src/final_tables.py` (repo) reads only files in the repository and writes `results/final/summary.md`,
`summary.json`, `tables.tex`. `src/final_figures.py` draws three figures from `summary.json`.
Conventions are in the script's docstring. Two choices differ from earlier notes:

- Pointer comparisons are set aside with the detector of `x_pointer` for every model, not with the
  fixed list `x_pointer/the23.jsonl`. On the 11 November data this removes 24 wrong answers instead of
  23 (the extra one is rejected by ESBMC), so the four 11 November runs have 2,008 wrong answers in
  total, not 2,009. Accepted counts are unchanged.
- Rows are per model run only. The single-answer runs (Qwen3-0.6B, 1.7B, 4B) are never added to the
  8-answer runs.

Check against earlier notes (before today's data): Llama 1 of 725, Coder 22 of 1,799, Qwen3-1.7B
10 of 1,949 at k=10 with intervals 0.00-0.44%, 0.39-2.36%, 0.00-1.27%: identical to
`nov30/cluster_ci_base_out.txt`. Wonda Qwen3-4B pick-of-8: 174 / 235-7-8-112 / 286, identical to
`nov30/loopsets_out.txt`. Proved-but-rejected at k=10 on the 11 November data: 0+1+1+32 = 34, as in
the README.

## 4. Results

AI-drafted working notes, not text for the course report. Filled in at about 17:50 on 4 December; 4.2 and 4.4 updated at about 18:05 after the retry finished.

### 4.1 Wonda Qwen3-0.6B, double-limit rerun (lake)

Finished at 17:40 (`wonda06_f16.full2x.done`). After the main UAutomizer pass, all 2,382 distinct
usable pairs have a verdict row. The 75 pairs that timed out were run again at double the limit
(`full2x_wonda06_f16.jsonl`):

- 40 easy pairs at 60 s: 21 TRUE, 3 FALSE, 16 TIMEOUT.
- 35 hard pairs at 240 s: 10 TRUE, 1 FALSE, 24 TIMEOUT.
- In total, 75 TIMEOUT before became 31 TRUE, 4 FALSE and 40 TIMEOUT after.

None of the 4 new FALSE pairs is accepted by ESBMC at bound 10 (see 4.4).

### 4.2 300 s retry of the base models' undecided pairs (insight)

The first process stopped between 17:30 and 17:40 without printing "done", after 393 of the 441
distinct pairs; nothing in the system journal explains the stop. The remaining 48 (all hard loops,
27 UNKNOWN and 21 TIMEOUT before, 92 answers) were run by the user unit `retry-base-dec04.service`
(`retry_base_undecided.py 8 300`, which skips finished pairs), 17:47:17 to 18:02:36, ending with
"done". `retry_base.jsonl` now holds all 441 of 441 distinct pairs, one row each.

Before -> after for all 441 pairs:

- 283 UNKNOWN -> 283 UNKNOWN (UAutomizer gives up in about 5 s; more time does not help).
- 17 ERROR -> 17 ERROR.
- 141 TIMEOUT -> 16 TRUE, 4 FALSE, 116 TIMEOUT, 4 ERROR, 1 UNKNOWN.
- In total: 20 of 441 pairs decided (16 proved, 4 refuted).

The last 48 pairs added 3 proved (21 TIMEOUT -> 3 TRUE, 18 TIMEOUT; 27 UNKNOWN -> 27 UNKNOWN) and no
refuted pair: two `freire2_valuebound10_1.c::INVARIANT_MARKER_1` variants of `4*s - 12*r*r == 1`
(232 s and 279 s) and one `dijkstra-u_valuebound2_3.c::INVARIANT_MARKER_2` polynomial (172 s). They
cover 5 answers, all Qwen3-1.7B (8 per loop). Table changes against the 17:50 tables, Qwen3-1.7B
(8 per loop) only: proved 646 -> 651 and undecided 250 -> 245 (of 2,851 usable); proved with no
ESBMC answer at k=10 86 of 646 -> 86 of 651 (13.3% -> 13.2%), at k=50 231 of 646 -> 231 of 651
(35.8% -> 35.5%); proved with product, % or / 78 of 311 -> 78 of 316; pick-one-of-8 first answer
proved 79 -> 80, first accepted at k=10 111 / 2 / 12 / 237 -> 113 / 2 / 10 / 237 (proved / wrong /
undecided / none accepted, of 362 loops), some answer proved 132 -> 134. Wrong counts and every
accepted-wrong count are unchanged.

Two of the 4 newly refuted pairs are accepted by ESBMC at bound 10 and rejected at bound 50 (4.4).
They are why the base-model counts in `nov30/notes.md` moved: Llama-3.2-1B went from 1 to 2 wrong
answers accepted at k=10, and Qwen2.5-Coder-1.5B from 22 to 23. Both were already in the 17:12
tables, because those read the partial retry file.

### 4.3 Final table, wrong invariants accepted at k=10, all 362 loops

From `results/final/summary.md` (pointer comparisons with 0 or NULL set aside). Each row is one
model run. Runs with different numbers of answers per loop are not added together.

| model | answers per loop x 362 loops | wrong | accepted at k=10 | 95% interval (programs resampled) |
|---|---|---|---|---|
| Qwen3-0.6B | 1 | 211 | 1 of 211 (0.5%) | 0.00% to 1.47% |
| Qwen3-1.7B (1 per loop) | 1 | 226 | 0 of 226 (0.0%) | 0.00% to 0.00% |
| Qwen3-4B | 1 | 212 | 0 of 212 (0.0%) | 0.00% to 0.00% |
| Wonda Qwen3-4B | 8 | 1,359 | 7 of 1,359 (0.5%) | 0.00% to 1.61% |
| Llama-3.2-1B | 8 | 726 | 2 of 726 (0.3%) | 0.00% to 0.88% |
| Qwen2.5-Coder-1.5B | 8 | 1,801 | 23 of 1,801 (1.3%) | 0.44% to 2.36% |
| Qwen3-1.7B (8 per loop) | 8 | 1,955 | 10 of 1,955 (0.5%) | 0.00% to 1.27% |
| Wonda Qwen3-0.6B | 8 | 1,807 | 1 of 1,807 (0.1%) | 0.00% to 0.17% |

Wonda Qwen3-0.6B, final: 2,875 usable answers, 3 pointer comparisons set aside. Of the 2,872
left, 842 proved, 1,807 wrong and 223 undecided. At 17:12 it was 812 proved, 1,801 wrong and 259
undecided. Coverage: every usable answer of every run has a UAutomizer verdict row and an ESBMC
verdict at all six bounds (the coverage table in `summary.md` is all zeros).

### 4.4 Audit

New wrong invariants accepted at k=10 since the 17:12 snapshot: none. Compared pair by pair for all
eight runs and both loop sets, the lists are identical. The counts at k=10 are unchanged (1, 0, 0,
7, 2, 23, 10, 1). What changed after 17:12 is only proved, wrong and undecided counts: Coder proved
751 -> 764, Wonda 0.6B as in 4.3.

There were no new accepted pairs, so instead `scripts/demo_one.py <loop> <invariant> 2,10,20,50`
was run on all 8 pairs that the two reruns newly refuted:

| pair | from | ESBMC k=2 / 10 / 20 / 50 | UAutomizer (demo limit 30 s / 120 s) |
|---|---|---|---|
| `nested_delay_notd2_1.c::INVARIANT_MARKER_2`, `b<=a` | retry, Llama | ACCEPT / ACCEPT / ACCEPT / REJECT | TIMEOUT |
| `bh2017-ex-add_2.c::INVARIANT_MARKER_1`, `m + n <= 60` | retry, Coder | ACCEPT / ACCEPT / ACCEPT / REJECT | TIMEOUT |
| `sll-buckets-2_3.c::INVARIANT_MARKER_5`, `item != NULL && itr == NULL` | retry | ACCEPT / REJECT / REJECT / TIMEOUT | TIMEOUT |
| `egcd-ll_unwindbound10_3.c::INVARIANT_MARKER_1`, `(b == ((x * q) + (y * s))) && (counter < 10)` | retry | ACCEPT / REJECT / REJECT / REJECT | TIMEOUT |
| `prodbin-ll_valuebound5_1.c::INVARIANT_MARKER_1`, `z + x*y == a*b && ...` | Wonda 0.6B 2x | ACCEPT / REJECT / REJECT / REJECT | FALSE 12.5 s |
| `dll-rb-cnstr_1-2_3.c::INVARIANT_MARKER_2`, `end == NULL \|\| end->colour == BLACK` | Wonda 0.6B 2x | REJECT / REJECT / REJECT / TIMEOUT | FALSE 20.0 s |
| `sll-buckets-2_3.c::INVARIANT_MARKER_4`, `bcki != NULL && (...)` | Wonda 0.6B 2x | REJECT / REJECT / REJECT / TIMEOUT | FALSE 16.7 s |
| `eureka_01-1_1.c::INVARIANT_MARKER_5`, `i == 0 \|\| distance[i] >= 0` | Wonda 0.6B 2x | ACCEPT / REJECT / REJECT / TIMEOUT | FALSE 108.3 s |

- The two pairs accepted at k=10 are late failures that a larger bound confirms. ESBMC rejects
  both at k=50 and accepts both at k=20.
- The other 6 are rejected at k=10, matching the stored ESBMC verdicts.
- UAutomizer refutes the 4 Wonda pairs again within the demo's limit. The 4 retry pairs needed
  more than 30 s (their stored FALSE took 85 to 189 s at the 300 s limit), so the demo times out on
  them. This is consistent, not a contradiction.

Raw-row spot check, 5 random rows of each file (seed 1). In `full2x_wonda06_f16.jsonl` the
verdicts are TIMEOUT at 60.0 s, TRUE at 140 s (limit 240), TIMEOUT at 60.0 s, FALSE at 16.8 s and
TRUE at 27.6 s. Across all 75 rows, every TIMEOUT sits at its limit (60 or 240 s) and every decided
row is under it. In `retry_base.jsonl` the rows are UNKNOWN at 4.5 s (3 rows), TIMEOUT at 300.0 s
and TIMEOUT at 300.05 s (drawn from the first 393 rows). Across all 441 rows, every TIMEOUT is at
300.0 to 300.14 s, UNKNOWN takes 3.7 to 63 s, TRUE takes 35 to 279 s and FALSE 85 to 189 s. Nothing
looks wrong.

After the 48 remaining pairs (18:05): the k=10 accepted-wrong lists in `summary.md` are again
identical for all eight runs and both loop sets (`git diff` touches only the Qwen3-1.7B proved and
undecided rows). No new accepted pair, so no new `demo_one.py` run was needed.

### 4.5 Figure fix

In `src/final_figures.py` the legends of `fig_bound_curve` and `fig_proved_side` now sit below the
axes. Inside, they covered the Wonda Qwen3-0.6B line and the 41.7% bar.

## 5. Demo script

`scripts/demo_one.py` grades one pair with both tools. On
`fermat2-ll_unwindbound20_1.c::INVARIANT_MARKER_1` with `counter < 20`: ESBMC ACCEPT at k=2 and
k=10, REJECT at k=20, UAutomizer FALSE in 5.7 s; 6.5 s wall time in total.
