# x_lake/audit: coordinator's checks on the three base models (24 November)

AI-drafted working notes. Everything here was written and run by the coordinator, separately from
`../analyze_lake.py`. Run every script from `experiments/nov23`.

## Files

| file | what it does |
|---|---|
| `recount.py <tag> ...` | recount of one model from `../results/{cand,cheap,full,full2x}_<tag>.jsonl`; shares no code with `analyze_lake.py`. Matched `../analysis.md` for all three models. |
| `combined.py` | seven-model table. Wrong = UAutomizer FALSE in the main pass or in the longer-limit rerun (`x_undecided/retry.jsonl` for the 11 November data, `full2x_*` for lake). The 23 pointer comparisons of `x_pointer/the23.jsonl` are set aside. Writes `combined.json`, `combined_out.txt`. |
| `first_reject.py` | smallest of the six bounds that rejects each wrong answer. Writes `first_reject.json`. |
| `firsttrip_lake.py [workers]` | first failing trip for every distinct wrong pair: binary search for the smallest rejecting bound s (up to 128), then binary search for the smallest t with `(++__trips > t) || (inv)` rejected at bound s. Output `firsttrip_lake.jsonl`; `firsttrip_summary.py` writes `firsttrip_lake_summary.json`. |
| `other_checkers.py` | reading C (bounded, `--multi-property`) and k-induction (`--max-k-step 10`) on the distinct wrong pairs that the bound-10 check accepts. Output `other_checkers.jsonl`. |
| `other_checkers_all.py [workers]` | the same two checkers on every distinct valid pair of the three models (4,108). Output `other_checkers_all.jsonl`; `other_checkers_analyze.py` joins it with UAutomizer and the bound-10 check and writes `other_checkers_summary.json`. |

## Hand checks (ESBMC, our usual flags, files in the session scratchpad)

Each wrong invariant below is accepted one bound below its failing trip and rejected at it.

| loop | invariant | accepted at | rejected at |
|---|---|---|---|
| fermat2-ll_unwindbound20_1 m1 | `counter < 20` | 19 | 20 |
| sqrt1-ll_unwindbound50_4 m1 | `counter < 50` | 49 | 50 |
| egcd-ll_unwindbound50_5 m1 | `(counter >= 0 && counter < 50)` | 49 | 50 |
| mannadiv_unwindbound100_1 m1 | `counter < 100` | 99 | 100 |
| geo1-u2_unwindbound100_1 m1 | `counter < 100` | 99 | 100 |
| bh2017-ex-add_2 m1 | `(n <= 60) && (m < 60)` | 60 | 61 |

`firsttrip_lake.py` gives the same trips for these six.

## Text search for the off-by-one counter limit

On the 103 loops whose file name contains `unwindboundN`, an answer is counted as "strict limit" if,
with spaces and parentheses removed, it contains `counter<N`, `counter<=N-1` or `N>counter`.
This is a text match, not a semantic one. Counts are in the report (section 3.8).

## What went wrong on the way

- `other_checkers_all.py` was first started on insight with 10 workers and no memory guard. Some ESBMC
  runs of reading C grew to 2 to 3 GB each, and together with the model server already on that machine
  they left about 1 GB available. I stopped the batch by PID at 1,692 of 8,216 runs and moved the rest
  to lake (`~/cse216_igg/oc/`, 5 workers, waits while less than 8 GB is available).
- The first start on lake produced 6,524 `BUILD_ERROR` rows in 12 seconds because `gcc` was not on the
  path. Those rows were deleted and the batch restarted with `~/cse216_igg/bin` on the path.
- The repo's `run_cheap.py` copies a rejection at one bound to all larger bounds without running them
  (rows marked `carried`), in the lake data and in the 11 November data alike. The hand checks above
  and `firsttrip_lake.py` ran the larger bounds for real on the cases that matter.

## Results (final, 24 November 02:20)

- Seven-model table: `combined_out.txt`. Three base models: 33 of 4,473 wrong answers accepted at bound 10
  (Llama 1 of 725, Coder 22 of 1,799, Qwen3-1.7B 10 of 1,949); 19 distinct invariants.
- First failing trip, 2,796 distinct wrong pairs: trip 1: 2,340; 2: 357; 3: 48; 4: 9; 5 to 10: 27;
  later: 14 (trips 20 x4, 21 x1, 50 x4, 61 x2, 100 x3); 1 pair with no ESBMC answer at any bound.
  1,128 ESBMC runs, no timeout or error.
- Other checkers on all 4,108 distinct valid pairs (`other_checkers_analyze_out.txt`): reading C accepts
  103 of 871 proved and 6 of 2,796 wrong (5 on nested_delay_notd2_1, 1 on sll-01-2_9, not investigated);
  it rejects all 14 late failures. k-induction proves 589 of 871 proved and 0 wrong; its 19 "unknown" on
  wrong pairs are exactly the 19 pairs the bound-10 check accepts.
  The first 1,692 rows were produced on insight, the rest on lake (same ESBMC build; lake's copy matched
  insight on 30 of 30 pairs in `../check/`). 293 ERROR rows per checker are ESBMC parse errors on the
  candidate (for example `use of undeclared identifier 'true'`), all on pairs UAutomizer also did not decide.
