# Bounded check versus full verifier on model-written loop invariants

CSE 216 (Formal Methods, UCSC, Fall 2026), Team 10 course project. Preliminary work.

## Question

Small language models are trained to write loop invariants for C programs, and the training
signal is an automatic grader. A full verifier is slow, so a bounded model checker is used as a
cheaper grader. A bounded check can accept a false invariant when the violation needs more loop
iterations than the bound. We measure how often that happens on invariants that small models
write, and how it changes with the bound.

The question comes from the limitations section of the Loop-R1 preprint, which uses ESBMC with
bound k < 10 in its reward and says this "may introduce false positives". We found no
measurement of how many. No model training is involved here.

## Results

All tables are in `results/final/summary.md` (also `summary.json` and `tables.tex`), produced by
`src/final_tables.py` from the raw verdict files in this repository. The figures
(`results/final/fig_bound_curve`, `fig_pick_of_8`, `fig_proved_side`, PDF and PNG) come from
`src/final_figures.py`. The notes for the last runs are in `experiments/dec04/notes.md`.

Wrong invariants (UAutomizer FALSE) that the bounded check accepts, all 362 loops. Pointer
comparisons with 0 or NULL are set aside (undefined C, see `experiments/nov23/x_pointer`). Each
row is one model run. Runs with 1 and with 8 answers per loop are never added together. The
interval resamples whole programs.

| model | answers per loop x loops | wrong | accepted at k=1 | accepted at k=10 | 95% interval at k=10 |
|---|---|---|---|---|---|
| Qwen3-0.6B | 1 x 362 | 211 | 65 of 211 (30.8%) | 1 of 211 (0.5%) | 0.00% to 1.47% |
| Qwen3-1.7B (1 per loop) | 1 x 362 | 226 | 51 of 226 (22.6%) | 0 of 226 (0.0%) | 0.00% to 0.00% |
| Qwen3-4B | 1 x 362 | 212 | 61 of 212 (28.8%) | 0 of 212 (0.0%) | 0.00% to 0.00% |
| Wonda Qwen3-4B | 8 x 362 | 1,359 | 553 of 1,359 (40.7%) | 7 of 1,359 (0.5%) | 0.00% to 1.61% |
| Llama-3.2-1B | 8 x 362 | 726 | 145 of 726 (20.0%) | 2 of 726 (0.3%) | 0.00% to 0.88% |
| Qwen2.5-Coder-1.5B | 8 x 362 | 1,801 | 476 of 1,801 (26.4%) | 23 of 1,801 (1.3%) | 0.44% to 2.36% |
| Qwen3-1.7B (8 per loop) | 8 x 362 | 1,955 | 416 of 1,955 (21.3%) | 10 of 1,955 (0.5%) | 0.00% to 1.27% |
| Wonda Qwen3-0.6B | 8 x 362 | 1,807 | 576 of 1,807 (31.9%) | 1 of 1,807 (0.1%) | 0.00% to 0.17% |

UAutomizer TIMEOUT, UNKNOWN and ERROR are never counted as right or wrong. The undecided counts,
the 155 long loops, the proved invariants the check rejects or does not answer, and the pick-one-of-8
comparison are in `results/final/summary.md`. The earlier tables (`results/summary.md`, 11 November
data only) are kept for reference.

## How it works

For each candidate invariant we build one C file, the *correctness query*: the original program
with `assert(candidate)` at the top of the loop body. Both graders check that same file.

| | Full grader | Cheap grader |
|---|---|---|
| Tool | UAutomizer (SV-COMP 2025 release) | ESBMC 8.6 |
| Explores | all executions | executions with at most k entries into each loop body |
| Answers | TRUE, FALSE, or no answer | ACCEPT, REJECT, or no answer |
| Time limit | 30 s easy loops, 120 s hard loops | 30 s |

A candidate is counted as wrong only when UAutomizer returns FALSE. Timeouts are a separate
category for both tools.

## Layout

```
src/paths.py          where the external tools live
src/queries.py        builds the correctness and sufficiency queries (uses Wonda's AstProgram)
src/cheap_grader.py   ESBMC bounded check, flags and verdict parsing
src/full_grader.py    UAutomizer wrapper
src/generate.py       samples candidate invariants from a model served by vLLM
src/run_cheap.py      bounded check over a candidates file, at several bounds
src/run_full.py       UAutomizer over a candidates file
src/analyze.py        joins both verdicts, counts disagreements, writes results/ (11 November data)
src/final_tables.py   final tables for every model run, writes results/final/summary.{md,json}, tables.tex
src/final_figures.py  the three final figures from results/final/summary.json (needs matplotlib)
scripts/setup.sh      fetches Wonda, UAutomizer and ESBMC into third_party/
scripts/gen_batch.sh  serve one model, sample, stop the server
scripts/import_prior_runs.py   imports the candidates graded on 2026-11-10
scripts/show_query.py prints the C file for one candidate
scripts/demo_one.py   grades one (loop, invariant) pair with both tools at chosen bounds
data/instances.json   362 loops from 219 InvBench programs (from the Wonda evaluation set)
data/candidates*.jsonl  sampled invariants; batch 1 already carries UAutomizer verdicts
results/              raw verdicts (jsonl), summary tables, examples, figure
results/final/        final tables and figures for all eight model runs
experiments/          follow-up runs and their notes (see experiments/README.md)
docs/                 LaTeX write-up
```

## Reproduce

```bash
scripts/setup.sh                                  # tools into third_party/, Python env
cd src
python run_cheap.py ../data/candidates.jsonl ../results/cheap_single.jsonl
python run_full.py  ../data/candidates_w4b8.jsonl ../results/full_w4b8.jsonl
python run_cheap.py ../data/candidates_w4b8.jsonl ../results/cheap_w4b8.jsonl
python analyze.py
```

Sampling new candidates needs a GPU and vLLM: `scripts/gen_batch.sh <tag> <hf model> <n>`.

## Things that changed the numbers

1. ESBMC lets `malloc` fail by default and UAutomizer does not. Fixed with `--force-malloc-success`.
2. ESBMC wraps signed integers; UAutomizer proved invariants that are false under wraparound.
   With ESBMC's `--ir` (mathematical integers) the three cases we tested agree again. Not fixed;
   reported as its own category.
3. The benchmark programs use `NULL` without a header. ESBMC needs a one-line definition.

## Known limits

- The bounded check is our reconstruction of one sentence in the Loop-R1 preprint. Their code is
  not public and their reward has other terms we do not reproduce.
- 103 of the 362 loops are in programs whose loops are capped by a small constant, where a
  bounded check is complete once k reaches the cap.
- Both graders ran at the same time on one 32-core machine, so some timeouts may be load.
- Six of the eight model runs are Qwen3 based; the others are Llama-3.2-1B and Qwen2.5-Coder-1.5B.

## Credits and data

Programs and prompt come from [Wonda](https://github.com/idopinto/wonda) (MIT) and InvBench
(Quokka, arXiv:2509.21629). Verifiers: [Ultimate Automizer](https://ultimate-pa.org) and
[ESBMC](https://github.com/esbmc/esbmc).

## Note on authorship

The code and notes in this repository were drafted with an AI assistant. The course report must
be written by the team in their own words, and the team must be able to explain every line here.
