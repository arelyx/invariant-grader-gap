# 30 November: checks against the 17 November work split

AI-drafted working notes, not text for the course report. Everything here was run on `insight`
on 8 pinned processor threads, between 17:43 and 17:55. The repository was only read. The
teammate's pull request 1 (branch `long-loops`) was read through the GitHub API without fetching.

## 1. The long-loop rule of pull request 1, applied to all seven models

`loopsets.py` (output `loopsets_out.txt`, numbers `loopsets.json`). It uses the same expression
as the pull request to find counter-capped programs and reproduces its figure exactly: 27 of
1,408 wrong answers accepted at bound 10 on the 259 loops without a counter cap (pointer cases
in, main UAutomizer pass only).

The 259 loops are not all long, and the 103 dropped loops are not all short. By the trip
classification of `nov23/x_trips/trips_final.json`:

- 259 without a counter cap: 130 can make more than 10 trips, 118 provably never do, 11 unknown.
- 26 with a cap of 20, 50 or 100: 25 can make more than 10 trips, 1 never does.
- 77 with a cap of 10 or less: all 77 never do.

Wrong answers accepted at bound 10, pointer cases set aside, longer UAutomizer rerun included:

| loops | four Qwen3 models, 11 Nov | three base models | Qwen2.5-Coder-1.5B alone |
|---|---|---|---|
| all 362 | 8 of 2,009 (0.4%) | 33 of 4,473 (0.7%) | 22 of 1,799 (1.2%) |
| 259 without a counter cap (pull request rule) | 8 of 1,399 (0.6%) | 17 of 3,118 (0.5%) | 7 of 1,255 (0.6%) |
| 26 with a cap of 20 or more | 0 of 140 | 16 of 352 (4.5%) | 15 of 143 (10.5%) |
| 77 with a cap of 10 or less | 0 of 470 | 0 of 1,003 | 0 of 401 |
| 155 that can make more than 10 trips | 8 of 852 (0.9%) | 33 of 1,863 (1.8%) | 22 of 775 (2.8%) |
| 196 that never make more than 10 trips | 0 of 1,119 | 0 of 2,499 | 0 of 973 |
| 11 unknown | 0 of 38 | 0 of 111 | 0 of 51 |

So for the base models the pull request's rule removes 16 of the 33 accepted wrong answers,
because the off-by-one limits on the counter sit on the capped loops with a cap of 20 or more.
Per-model tables at all six bounds are in `loopsets_out.txt`.

## 2. Pick one of 8 answers per loop

Same script, last block. For each loop take the first of the 8 answers that the bounded check
accepts and look up UAutomizer's verdict on it. Of 362 loops:

| model | first answer proved | first answer accepted at bound 10: proved / refuted / undecided / none accepted | some answer proved |
|---|---|---|---|
| Wonda Qwen3-4B | 174 | 235 / 7 / 8 / 112 | 286 |
| Llama-3.2-1B | 64 | 128 / 1 / 20 / 194 | 149 |
| Qwen2.5-Coder-1.5B | 91 | 226 / 5 / 17 / 114 | 247 |
| Qwen3-1.7B (lake) | 79 | 111 / 2 / 12 / 237 | 132 |

Pointer cases are not set aside in this table: 5 of Wonda's 7 refuted picks are pointer
comparisons. Bounds 1, 2 and 50 and the 155-loop subset are in `loopsets_out.txt`.

## 3. Base models: proved by UAutomizer, rejected by the bounded check

`proved_rejected_base.py`, output `proved_rejected_base.jsonl`, raw ESBMC outputs in `raw_pr/`.
16 answers, 10 distinct (loop, invariant) pairs (Llama 4, Coder 3, Qwen3-1.7B 9 answers). For each
pair, at its smallest rejecting bound: 32-bit ESBMC rejects again in 10 of 10; with `--ir` it
accepts 10 of 10; with `--overflow-check --unsigned-overflow-check --multi-property` it reports
at least one failed arithmetic-overflow claim in 10 of 10. Not done: matching each
counterexample to the overflow, which was done for the 20 pairs of the 11 November data.

## 4. Reading B timeouts rerun on a quiet machine

`b_rerun.py` (108 runs, 30 s limit, 8 workers), `b_merge.py`, output `b_merge_out.txt`.
All 72 candidate runs and 36 no-candidate runs that timed out on 23 November were run again.
Candidate runs: 15 accept, 6 reject, 51 time out again. No-candidate runs: 5 accept, 1 reject,
30 time out again. The answered reruns took 4.7 to 27.6 s, so these are slow programs and the
earlier timeouts were mostly not caused by load.

After merging: both the candidate run and the no-candidate run answer for 349 of the 400 pairs
(328 before), and the two verdicts are the same in 349 of 349. The other 51 time out in both.
Of the 292 UAutomizer-wrong invariants in the sample that our check rejects on trip 1, reading B
now accepts 195 (187 before). The conclusion of the 23 November notes is unchanged.

## 5. The wrong invariant that reading C accepts on a linked list

`list->next == NULL` at loop 1 of `sll-01-2_9`. The loop appends a node to the list on every
trip, so the statement is false from trip 2, and the plain bounded check rejects it at bound 2.
Reading C (`--loop-invariant-check --unwind 10 --no-unwinding-assertions --multi-property`)
reports the base case and the inductive step both PASSED.

Probes in `probe/`, run with the same flags:

| file | loop body | invariant | inductive step |
|---|---|---|---|
| p1 | `end->next = malloc(..); end = end->next; end->next = NULL;` with `end == list` on entry | `list->next == NULL` | PASSED (wrong) |
| p2 | `list->next = malloc(..);` | `list->next == NULL` | FAILED (right) |
| p3 | `*p = 1;` with `p == &a`, p never assigned in the loop | `a == 0` | FAILED (right) |
| p4 | `end->next = malloc(..); end = list;` | `list->next == NULL` | PASSED (wrong) |
| p5 | `*p = 1; p = &a;` with `p == &a` on entry | `a == 0` | PASSED (wrong) |

In p5 the loop sets `a` to 1 on its first trip. What the five probes have in common: the wrong
PASSED appears exactly when the loop assigns the pointer it writes through. My reading is that
ESBMC 8.6 forgets the pointer's value for the inductive step, as it does for every variable the
loop assigns, and then does not consider that the pointer may point at something the invariant
mentions. I did not read ESBMC's source, so this is an inference from tool output.

## 6. Draft figures

`fig_bound_curve_models.png/.pdf` (from `loopsets.json`) and `fig_disagreements.png/.pdf`
(counts typed in from sections 3.1, 3.2, 3.5, 3.6 and 3.8 of the report page and from item 3
above). matplotlib is not installed in the repo's environment; the figures were drawn with
`uv run --no-project --with matplotlib python <script>`. The zero points on the log axis of the
first figure are drawn at 0.03 and labelled 0.

`fig_pick_of_8.png/.pdf` (script `fig_pick_of_8.py`, from `loopsets.json`) draws the table of
section 2 as bars, all 362 loops.

## 7. The bounded check's own timeouts, rerun on a quiet machine

`esbmc_timeouts_rerun.py` (12 workers on 16 pinned threads, 30 s limit, memory guard),
`esbmc_timeouts_analyze.py`, output `esbmc_timeouts_analyze_out.txt`. In the 11 November data
261 answers (149 distinct pairs) have TIMEOUT at bound 10. All 149 were run again at bound 10:
141 time out again, 7 are accepted, 1 is rejected. The one UAutomizer-wrong answer among them is
rejected, so no wrong answer becomes an accept and the headline count does not move.

The table of the report page's section 4.1, correct invariants (main UAutomizer pass, 1,628):

| correct invariants | number | no answer at bound 10 on 11 Nov | still no answer on the quiet machine |
|---|---|---|---|
| with a product of variables, `%` or `/` | 897 | 206 (23.0%) | 193 (21.5%) |
| without | 731 | 3 (0.4%) | 2 (0.3%) |

So the timeouts on multiplication invariants are a property of the check and not of machine load.
Bound 50 was not rerun.

## 8. The 30 reading-C rejections that fit none of the three checks

`readingC_other30_out.txt`. Of the 30 UAutomizer-proved base-model invariants in question: 18
pass the base case and the first inductive-step claim and fail a second inductive-step claim,
which is the ESBMC 8.6 behaviour described in the report page's section 5.3 (the candidate is
also applied to a later loop of the same function). The other 12 have the base case UNKNOWN
(the solver gave no answer on it), the inductive step passed and the program assertion failed.

## 9. Independent recount of the README numbers

A separate agent recomputed, with its own code and without the existing scripts, every number
of the loop-set table and the per-model counts in `experiments/README.md` from the raw result
files. All matched. Its script is `audit_readme/audit.py`.

Addendum to 7: the same split on the three base models, from existing files with no new run
(`timeouts_base_models_out.txt`; their bounded check ran on the second machine). Correct
invariants that time out at bound 10: 150 of 733 with a product of variables, `%` or `/` (20.5%),
17 of 897 without (1.9%).

## 10. Intervals that respect clustering, for the new rates

`cluster_ci_base.py`, output `cluster_ci_base_out.txt`. Whole programs are resampled with
replacement 5,000 times (seed 0), the method of `nov23/x_main_analysis/cluster_ci.py`.
Wrong answers accepted at bound 10, all loops:

| data | accepted | programs holding the accepted ones | 95% interval |
|---|---|---|---|
| four Qwen3 models, 11 Nov data | 8 of 2,009 (0.40%) | 1 of 212 | 0.00% to 1.24% |
| three base models | 33 of 4,473 (0.74%) | 10 of 219 | 0.23% to 1.48% |
| Qwen2.5-Coder-1.5B | 22 of 1,799 (1.22%) | 9 of 214 | 0.39% to 2.36% |
| Qwen3-1.7B (lake) | 10 of 1,949 (0.51%) | 3 of 198 | 0.00% to 1.27% |
| Llama-3.2-1B | 1 of 725 (0.14%) | 1 of 202 | 0.00% to 0.44% |

The intervals overlap, so the data do not show that the rates differ between models. What does
differ is the spread: one program in the 11 November data, nine for the Coder model. The same
table on the 155 loops that can pass 10 trips is in the output file.
