# experiments: follow-up work of 23 and 30 November 2026

Everything in this folder was drafted and run by an AI assistant (Claude Code) as working
material for the team. None of it is text for the course report, which the team writes itself.
Every subfolder has a `notes.md` with the exact commands, the results with their denominators,
and what was left unfinished. Read the notes before quoting a number.

## How to read the paths

The scripts were first run from a folder next to this repository, with absolute paths to that
folder and to the repository. Those paths are now computed from each script's own location
(`_REPO` in Python, `$IGG_REPO` in shell), so the analysis scripts run from a fresh clone after
`make setup`; `nov30/loopsets.py`, `nov30/cluster_ci_base.py` and `nov30/esbmc_timeouts_analyze.py`
reproduce their committed `*_out.txt` files byte for byte. Nothing else in the scripts was changed.
Some scripts still expect to be started from their own folder, and scripts that read the raw tool
logs left out below cannot run. The scripts under `nov23/x_lake/lake/` and `nov30/x_wonda_small/lake/`
ran on a second machine and keep its paths. The result files are complete and can be read as they are.

## What was left out

- Raw tool outputs (ESBMC and UAutomizer logs, about 600 MB).
- Reading notes on papers and lectures, because they quote the sources at length.
- Two runs that are not used in any result: invariants written by Claude models and by a
  quantised model as a "second family". They are outside the scope of the project.
- Model weights and conversion files.

## Folders

| folder | question | main result |
|---|---|---|
| `nov23/x_pointer` | What are the 23 accepted pointer invariants (`0 < head`)? | Comparing a pointer with 0 using `<` is undefined in C. ESBMC accepts them at every bound and UAutomizer refutes them, so they are set aside. 4 of 1,993 wrong invariants remain accepted at bound 10. |
| `nov23/x_undecided` | Does a longer UAutomizer limit decide the 291 undecided answers? | All 213 distinct invariants rerun at 240 s. 53 decided: 39 proved, 14 refuted. The count of accepted wrong invariants becomes 8 of 2,009 (0.4%), all on one program with a 20-trip inner loop. |
| `nov23/x_overflow` | Are the 34 proved-but-rejected answers integer overflow? | Yes, all 20 distinct invariants. Also holds the `--ir` run over all 2,846 distinct invariants; `--ir` is not a clean replacement for the 32-bit check (see its notes). |
| `nov23/x_trips` | Which loops can make more than 10 trips, and on which trip do wrong invariants first fail? | 155 loops can, 196 provably cannot, 11 unknown (`trips_final.json`). In the 11 November data every caught wrong invariant fails by trip 4. |
| `nov23/x_main_analysis` | Interval by program, no-answer and restated-assertion analyses | Quick analyses; redo before quoting. |
| `nov23/x_mutants` | Do correct invariants that are changed slightly fail later? | 2 of 305 wrong changed invariants pass bound 10. |
| `nov23/x_loopinv_form` | Is our check the one Loop-R1 describes? | The paper's sentence fits three ways of running ESBMC. With the `__ESBMC_loop_invariant` marker and no special option, ESBMC ignores the candidate. With `--loop-invariant-check` it accepts 161 of 920 correct invariants. |
| `nov23/x_kinduction` | k-induction as the cheap checker | Proves 526 of 920 correct invariants and no wrong one; answers "unknown" on the wrong ones our check accepts. |
| `nov23/x_lake` | The three models Loop-R1 starts from (Llama-3.2-1B, Qwen2.5-Coder-1.5B, Qwen3-1.7B), full weights, 8 answers per loop | 33 of 4,473 wrong invariants accepted at bound 10 (Llama 1 of 725, Coder 22 of 1,799, Qwen3-1.7B 10 of 1,949). 21 of the 33 are late failures such as `counter < 50` on a loop capped at 50. `audit/` has a separate recount and the seven-model table. |
| `nov23/x_adversarial` | Can a model fool the check on purpose? | A large closed model, told how the check works, fools it on 82 of 362 loops. The three small models manage 5, 8 and 2 loops. |
| `nov23/x_ranking` | The same measurement for ranking functions | Only the instrumentation is worth keeping; the data came from models outside the project's scope. |
| `nov30` | Checks against the work split of 17 November | See below. |
| `dec04` | Finish Wonda 0.6B grading, retry the base models' undecided answers at 300 s | See "Open" below and `dec04/notes.md`. |

## 30 November: against the work split of 17 November

| row of the plan | status |
|---|---|
| Rerun the 291 undecided with a longer limit | done (`nov23/x_undecided`) |
| Rerun the overflow cases with `--ir`, across all candidates | done (`nov23/x_overflow`, Task A and Task B) |
| Second model family, or Wonda's 0.6B and 1.7B | done for a second family (`nov23/x_lake`). Wonda's 0.6B model was started on 30 November and is only partly graded (`nov30/x_wonda_small`): 811 of 2,875 usable answers accepted at bound 10, UAutomizer decided 643 of those (642 proved, 1 refuted pointer comparison), and it never ran on the other 2,064, so there is no rate. No 1.7B model under the Wonda name exists. |
| Long-loop analysis | pull request 1; see the note below |
| Trace the 23 pointer cases | answered in `nov23/x_pointer` |
| Figures | drafts in `nov30/fig_*.png` |

Note on the long-loop rule of pull request 1. It drops the 103 loops capped by a shared counter.
Of those, 26 have a cap of 20, 50 or 100, and 25 of the 26 can make more than 10 trips. Of the
259 loops it keeps, 118 provably never make more than 10 trips. For the base models the rule
removes 16 of the 33 accepted wrong invariants. Wrong invariants accepted at bound 10:

| loops | four Qwen3 models, 11 Nov data | three base models | Qwen2.5-Coder-1.5B alone |
|---|---|---|---|
| all 362 | 8 of 2,009 (0.4%) | 33 of 4,473 (0.7%) | 22 of 1,799 (1.2%) |
| 259 kept by the pull request | 8 of 1,399 (0.6%) | 17 of 3,118 (0.5%) | 7 of 1,255 (0.6%) |
| 26 dropped, cap of 20 or more | 0 of 140 | 16 of 352 (4.5%) | 15 of 143 (10.5%) |
| 155 that can make more than 10 trips | 8 of 852 (0.9%) | 33 of 1,863 (1.8%) | 22 of 775 (2.8%) |

`nov30/loopsets.py` produces these and reproduces the pull request's 27 of 1,408 when it counts
the same way (pointer cases in, no longer rerun). The other items of `nov30/notes.md`: the base
models' 10 proved-but-rejected invariants are overflow cases too; the reading-B timeouts were
rerun and the conclusion did not change; ESBMC's `--loop-invariant-check` wrongly accepts an
invariant when the loop assigns a pointer and also writes through it (`nov30/probe/p5.c`).

Later the same evening (`nov30/notes.md`, items 7 to 10):

- The bound-10 timeouts of the bounded check were rerun on a quiet machine: 141 of 149 distinct
  invariants time out again. Correct invariants with a product of variables, `%` or `/` get no
  answer in 193 of 897 cases (21.5%), the rest in 2 of 731. The base models show the same split
  (150 of 733 against 17 of 897).
- Intervals that resample whole programs: 0.0% to 1.2% for the 11 November data (8 of 2,009, one
  program) and 0.4% to 2.4% for the Coder model (22 of 1,799, nine programs). They overlap, so the
  difference to report is in spread and kind, not in the rate.
- A separate recount of the tables in this file, with independent code, matched every number
  (`nov30/audit_readme/audit.py`).

## Open

Done on 4 December (`dec04/notes.md`):

- Wonda's 0.6B model is fully graded: 1 of 1,807 wrong invariants accepted at bound 10.
- All 441 undecided base-model pairs were retried at 300 s; 20 were decided (16 proved, 4 refuted).
- The final tables for all eight model runs are in `results/final/` (`src/final_tables.py`).

Still open:

- How to state the headline: 0.5% or less for most runs against 1.3% for the Coder base model, and
  the two differ in kind.
- 160 distinct pairs of the 11 November data still have no UAutomizer verdict after the longer-limit retry in `nov23/x_undecided`.
- The quick analyses in `nov23/x_main_analysis` have not been redone.
