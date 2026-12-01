# How the Loop-R1 check's result depends on where the candidate is placed and which ESBMC flags are used

ESBMC version run for every result here: `ESBMC version 8.6.0 64-bit x86_64 linux`
(`/home/arelyx/cse216-project/invariant-grader-gap/third_party/esbmc/release/bin/esbmc`).
Every run used the usual flags `--32 --no-pointer-check --no-bounds-check --no-div-by-zero-check
--force-malloc-success`, the NULL prelude and a 30 s limit. "Pair" means a distinct
(loop, invariant) pair. There are 2,846 of them. "Samples" counts every model sample, 3,935 valid in
total. UAutomizer classes come from the repo: wrong = 2,016 samples (1,713 pairs), proved = 1,628
(920), no answer = 291 (213).

## What was done

1. **Check files** (`src/build.py`). Wonda's `AstProgram` (the same object `src/queries.py`
   uses) builds the marked AST. The script finds the loop whose body begins with
   `INVARIANT_MARKER_n();` and inserts `__ESBMC_loop_invariant(<candidate>);` as the statement
   just before that loop. It puts the program's target `assert(...)` back at its place, turns
   every marker call into an empty statement, and prepends Wonda's PATCH (`assert`/`assume`
   definitions). Everything else is the same as the repo's correctness query, apart from two
   differences. The repo query drops the target assertion and asserts the candidate in the loop
   body; this file does neither. All 362 loops could be handled: 359 have the loop directly
   in a block; 2 have `L: while` (trex01-1_1 marker 1, written as `L: { inv; while ... }`);
   1 has the loop as an unbraced if-branch (tree_del_rec_3 marker 1, wrapped in braces).
   There is no `do-while` in the set. I checked these by eye in `eyeball/`: a single loop
   (geo1), a nested loop (egcd2 marker 2), a `for` loop (condmf), a file with 4+ loops
   (sll-buckets), the label case and the if-branch case.
2. **Small ESBMC tests** (`scratch/*.c`, and the coordinator's `t/*.c`). `esbmc --help` says
   nothing about where the marker must go. The help entries say:
   `--loop-invariant` "Verify using loop invariant + k-induction (combined mode). Still unwinds
   the loop; use when the property follows from the invariant alone".
   `--loop-invariant-check` "Verify using loop invariant havoc abstraction (standalone mode).
   Cuts the loop, so cost is independent of the bound; the only mode that reasons about the
   loop exit condition. Implies --check-vacuity".
   `--loop-frame-rule` "requires --loop-invariant-check".
   `--check-vacuity` gives "VERIFICATION UNKNOWN (vacuous discharge)" instead of SUCCESSFUL.
   The help does not say how `--unwind` interacts with these modes. What the tests showed:
   - A marker inside the loop body is ignored: `inbody.c` with `i == 7` gives SUCCESSFUL and no
     "Processing loop invariant" line.
   - Before a `for` loop, the base case is checked after the `for` initialiser runs
     (`for1.c`, `for3.c`), so no rewrite of `for` loops is needed.
   - A label or a brace between the marker and the loop is fine (`lab1.c`, `lab2.c`).
   - **Under `--loop-invariant-check`, one marker is applied to the marked loop and to every
     later loop in the same function, including loops nested inside it** (`seq.c`, `seq3.c`,
     `outer.c`, `outer2.c`). Loops before the marker are not affected (`pre.c`). Under
     `--loop-invariant` the marker applies only to the loop that follows it (`seq.c`, `pre.c`).
   - `--loop-invariant` with `--unwind 10 --no-unwinding-assertions` is accepted, but the run
     is k-induction ("Checking base case, k = 1 ... inductive step, k = 2"), and it still
     prints "unwinding assertion loop N" claims. On `twoloops.c` the output was the same with
     and without `--unwind 10`. I did not test this on the benchmark: job set `C2nounwind` was
     never run.
3. **Batches** (`src/batch.py`, `src/runner.py`, results in `out/*.jsonl`, one line per run).

| job | command flags (after the usual ones) | pairs | who ran it |
|---|---|---|---|
| B_baseline | `--unwind 10 --no-unwinding-assertions`, no candidate, target kept | 219 programs | me |
| B2_baseline | `--k-induction --max-k-step 10`, no candidate | 219 programs | me |
| B | `--unwind 10 --no-unwinding-assertions` | 400 sample | me |
| B2 | `--k-induction --max-k-step 10` | 400 sample | me |
| C | `--loop-invariant-check` | 2,190 of 2,846, stopped | me, stopped by coordinator |
| Cu | `--loop-invariant-check --unwind 10 --no-unwinding-assertions` | 2,846 | coordinator |
| Cump | Cu + `--multi-property` (every claim reported) | 2,846 | coordinator |
| C2 | `--loop-invariant --unwind 10 --no-unwinding-assertions` | random 500 (seed 0) | coordinator |

The B/B2 sample (seed 0) has two parts. The first is 300 of the 1,161 pairs that reading A
rejects at k=1 (292 of them UAutomizer-wrong, 5 proved, 3 no answer). The second is 100 of the
920 proved pairs. Analysis: `src/final.py`, whose output is `out/final_tables.md`. That file
holds every table below in full.

## Results

### B and B2: the marker is ignored, so the check reduces to "the program's own assertion holds"
- B: of the 300 pairs that reading A rejects on the first trip, 189 are accepted, 55 rejected
  and 56 time out. Of the 292 that UAutomizer calls wrong, B accepts 187.
- When both the candidate run and the no-candidate run of the same program answered, the
  verdict was the same in 244 of 244 cases (A-rejected sample) and 84 of 84 (proved sample).
  Every B reject is on a program whose own target fails within 10 unwindings with no
  candidate. There are 28 such programs, and the repo's UAutomizer run with no invariant
  calls 23 of them FALSE.
- B2 gives the same picture: the candidate run and the no-candidate run agree in 167 of 167
  and 65 of 65 answered cases. Of the 292 wrong pairs, B2 accepts 119; 72 of the 300 end
  UNKNOWN because k-induction stops at k = 10 without a result.
- Proved sample: B accepts 75/100, rejects 9, times out 16. B2 accepts 55, rejects 11,
  times out 10, UNKNOWN 24.
- Time per check: B median 1.73 s, mean 8.07 s. B2 median 1.26 s, mean 6.79 s.
- These are results on a sample. Because the candidate never changed a verdict, I did not run
  B or B2 on all pairs.

### C (`--loop-invariant-check`, no `--unwind`): stopped at 2,190 of 2,846
With no bound, ESBMC unwinds the program's other loops (the ones without a marker) without
limit. 1,150 of the 2,190 runs timed out. The coordinator counted timeouts by number of loops
in the file: 47 of 797 runs in one-loop files, 490 of 746 in two-loop files and 610 of 634 in
files with three or more loops. 8 timed-out pairs answered in about 1 s once
`--unwind 10 --no-unwinding-assertions` was added (`scratch/tcause/`). Over the runs that
finished, C accepted 0 wrong pairs (0 of the 1,582 wrong samples run) and 122 of the 1,263
proved samples run (62 distinct pairs). Median 30.0 s, mean 16.1 s.

### Cu (all 2,846 pairs) and Cump (the same, every claim reported)
Outcome counts are samples out of the UAutomizer class (pairs in brackets).

| outcome | Cu wrong /2016 | Cu proved /1628 | Cump wrong /2016 | Cump proved /1628 |
|---|---|---|---|---|
| accepted | 6 (6) | 321 (161) | 6 (6) | 320 (165) |
| rejected, base case of the marked loop | 1142 | 61 | 1354 | 100 |
| rejected, inductive step of the marked loop | 568 | 419 | 533 | 416 |
| rejected, same invariant on a later loop | 36 | 112 | 3 | 137 |
| rejected, program assertion only (base and step passed) | 0 | 35 | 5 | 182 |
| rejected, program assertion (base/step not both checked) | 209 | 254 | 6 | 11 |
| no answer: TIMEOUT / UNKNOWN | 19 / 36 | 305 / 121 | 102 / 7 | 406 / 56 |

When a run fails several claims, the reject is attributed in this order: base case, then
inductive step, then later loop, then program assertion. Cu stops at the first violated claim,
so its split is less exact. Time per check: Cu median 0.27 s, mean 2.86 s; Cump median
0.30 s, mean 4.74 s.

Cump per-claim results, samples (full tables, with distinct-pair columns, in
`out/final_tables.md`):
- Base case of the marked loop: wrong 1354 FAILED / 543 PASSED / 17 UNKNOWN / 102 not printed
  (timeout); proved 100 / 1051 / 71 / 406.
- Inductive step of the marked loop: wrong 1561 FAILED / 332 PASSED; proved 491 / 731
  (the rest timeout, or the claim was not printed).
- Program assertion: wrong 1101 FAILED / 538 PASSED / 212 UNKNOWN; proved 394 / 742 / 24.
- The same invariant on later loops: ESBMC attached it to at least one later loop in 461 of
  2,846 pairs (68 of 362 loops). The later-loop claim FAILED on 218 of those pairs:
  118 wrong, 85 proved, 15 no answer. Example: hard-u_unwindbound1_5, marker 1,
  `d == B * p && 1 <= B`, proved by UAutomizer. It passes base case and inductive step on its
  own loop, then fails the inductive step on the second loop (`raw/Cump/b4010a4f84.txt`).

The 6 wrong pairs that Cu and Cump accept, with the cause in the raw output:
- 4 on `nested_delay_notd2_1.c` marker 1 (`st == 0`, `0 <= c && c < SIZE`,
  `a % 2 == 0 && b % 2 == 0`, a long disjunction). `SIZE = 20` and the outer body contains
  `for (c = 0; c < SIZE; c++)`. With `--unwind 10 --no-unwinding-assertions` that inner loop
  is cut at 10 trips, so every path through the outer body is assumed away. Only the base
  case claim is generated ("Generated 1 VCC(s), 0 remaining", only "PASSED ... loop invariant
  base case"; `raw/audit/nested_delay_st0_Cump.txt`). Unbounded C rejects all 4 (3 at the
  inductive step).
- `dll-queue-1_4.c` marker 1 `0 < head` and `sll-buckets-2_3.c` marker 5 `0 <= bcki`: both
  compare a pointer with 0, and base case and inductive step both PASSED. These are the same
  pointer-versus-zero disagreement between the tools that reading A shows at every bound. I did
  not re-examine them here.

### C2 (`--loop-invariant --unwind 10 --no-unwinding-assertions`), random 500 pairs (seed 0)
0 of 360 wrong samples (311 pairs) accepted. 30 of 257 proved samples (22 of 150 pairs)
accepted. Proved samples rejected: base case 29, inductive step 63, program assertion
12 + 39, later loop 4. Proved samples with no answer: 77 timeouts and 3 UNKNOWN. Median
0.26 s, mean 2.97 s. On the 500, C2 accepts 7 pairs that Cu rejects. Five of the proved ones
are rejected by Cu only through the later-loop effect, which C2 does not have.

### Next to reading A (repo results, bound 10)
| reading | wrong accepted | proved accepted |
|---|---|---|
| A, assert in body, `--unwind 10` | 27/2016 | 1385/1628 |
| B (sample) | 187 of 292 sampled wrong | 75 of 100 sampled proved |
| B2 (sample) | 119 of 292 | 55 of 100 |
| C, unbounded (partial) | 0 of 1582 run | 122 of 1263 run |
| Cu | 6/2016 | 321/1628 |
| Cump | 6/2016 | 320/1628 |
| C2 (500 pairs) | 0 of 360 | 30 of 257 |

## Audit
- ERROR is never counted as accept or reject. All 70 Cu ERRORs (79 samples) are pairs that
  reading A also gives ERROR at every bound (70 of 70). They are candidate-text problems:
  63 "use of undeclared identifier" (e.g. `size` in brs2f, the same kind of message as Loop-R1
  Figure 5) and 7 other type errors (an argument that does not convert to the `_Bool`
  parameter of `__ESBMC_loop_invariant`, member access on a pointer, a misspelled identifier). None of them is a UAutomizer-wrong or a proved pair.
- UNKNOWN (99 in Cu) is ESBMC's vacuity or abstraction verdict: "every violated claim lies
  downstream of a loop invariant havoc ... VERIFICATION UNKNOWN". It is counted as no answer.
- A parsing bug I found and fixed: a program-assertion claim whose UNKNOWN text mentions
  "loop invariant" had been counted as an invariant claim. Invariant claims are now matched
  by the text starting with "loop invariant".
- Raw outputs, at least 20 per reading: `raw/B`, `raw/B2`, `raw/Cu`, `raw/Cump` (20 or 23
  each), `raw/C` (17), `raw/C2` (5, because the C2 sample overlaps the audit pairs only 5
  times), `raw/audit`, `scratch/tcause` (the coordinator's). I read the claim blocks of the 20 Cump
  raw outputs (18 answered, 2 timed out). In all 18, the parsed claims matched the printed
  "Results" block.
- Re-runs (`out/rerun.jsonl`, one at a time under `taskset -c 8-15`): 12 Cump cases gave the
  same verdict and claims in 11 of 12. The exception went TIMEOUT to UNKNOWN in 13.7 s on the
  now quiet machine, so the 30 s limit matters for the slow cases. 5 C2 cases matched in
  5 of 5. I made 18 ESBMC calls in total during the audit.
- Two pairs carry different UAutomizer and A verdicts across their samples. As in the repo's
  analyze.py, the first sample's verdicts are used.

## Not done or not verified
- C unbounded: 656 pairs not run (stopped on purpose).
- B and B2: sample only. C2: 500 of 2,846.
- `C2nounwind` (does `--unwind` change anything under `--loop-invariant`?) and `Cmp` were not
  run. Cump replaces Cmp.
- The cause of the 2 pointer-comparison accepts was not re-examined.
- Most runs were made on a heavily loaded machine. Times are wall-clock.

## What each reading rewards, and what can be said about Loop-R1
Reading A (assert in the body, bounded) accepts an invariant if it holds on the first k trips.
B and B2 (marker before the loop, no loop-invariant flag) never look at the candidate:
ESBMC ignores the marker, and the verdict is whatever the program's own assertion gives within
the bound. Under that reading every syntactically valid candidate gets the same verdict on a
given program; 187 of 292 sampled wrong invariants pass B. C, Cu and C2 (marker plus a
loop-invariant flag) reward something close to a real proof. The candidate must hold on entry
and be inductive by itself, and the program's assertion must follow from it once the loop is
abstracted. Under `--loop-invariant-check` the candidate must also be inductive for every later
loop in the same function. These readings accept 0 to 6 of the 2,016 wrong samples but only
10-20% of the proved ones (Cu 321/1628, C2 30/257, C 122/1263 run), against 85%
(1385/1628) under A.

The paper's Figure 5 shows that its check file uses `__ESBMC_loop_invariant(...)` before the
loop and keeps the program's assertions. That rules out reading A as a literal description of
their file. It does not say which flags they passed, and ESBMC with no loop-invariant flag
ignores the marker. We do not know their flags or ESBMC version, so we cannot tell which of
B, B2, C or C2 they ran. Our headline "1.3% of wrong invariants accepted at bound 10" belongs
to reading A only. The other readings give, on the same candidates, from 0% to roughly 64%
(B, sample). So the team should present the number as a property of our reconstruction, not
of Loop-R1's checker.
