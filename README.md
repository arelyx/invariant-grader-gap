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

## Quick start

Linux x86_64 with git, curl, unzip, Python 3.10 or newer and Java 21
(`sudo apt install git curl unzip python3-venv openjdk-21-jre-headless` on Ubuntu).

```bash
git clone https://github.com/arelyx/invariant-grader-gap.git
cd invariant-grader-gap
make all      # = make setup (Wonda, verifiers, .venv) + make models (7 models, ~29 GB) + make check
```

Or step by step:

| command | what it does | time, size |
|---|---|---|
| `make setup` | checks out Wonda (git submodule, pinned commit), downloads ESBMC 8.6 and UAutomizer (SV-COMP 2025) into `third_party/` with SHA-256 checks, creates `.venv` | ~1 min, 400 MB download |
| `make check` | grades three invariants of one loop with both tools and compares with the recorded verdicts | ~15 s |
| `make tables` | rebuilds `results/final/` (tables and figures) from the committed verdict files; `git status` should show no change | ~10 s |
| `make models` | downloads the seven models in `models.json` at their recorded revisions into the Hugging Face cache; `MODELS="q06b wonda06"` for a subset | ~29 GB for all |
| `make setup-gen` | adds `.venv-gen` with vLLM 0.33.0, for sampling new invariants | needs an NVIDIA GPU |
| `make generate TAG=q06b N=8` | serves one model with vLLM and samples N invariants per loop into `runs/q06b/candidates.jsonl`; `LOOPS=5` for a quick test | GPU, minutes to an hour |
| `make grade TAG=q06b` | ESBMC at bounds 1, 2, 5, 10, 20, 50 and UAutomizer on those answers, then a short summary | CPU, hours for a full run |

Grading and the tables need no GPU and no models. `make help` lists the targets.

Wonda is a git submodule (`third_party/wonda`, pinned to the commit the results used), and
`make setup` checks it out. Avoid `git clone --recurse-submodules`: Wonda's own repository has a
`data/InvBench` submodule entry with no URL, so the recursive step fails with
`fatal: No url found for submodule path 'third_party/wonda/data/InvBench'`. The files this project
uses are checked out anyway; run `make setup` after such a clone and carry on.

To look at one case by hand:
`.venv/bin/python scripts/demo_one.py "fermat2-ll_unwindbound20_1.c::INVARIANT_MARKER_1" "counter < 20" 2,10,20 --show`.

### Models

`models.json` lists every model behind the eight runs in the results table:

| tag | Hugging Face model | runs |
|---|---|---|
| `q06b` | Qwen/Qwen3-0.6B | Qwen3-0.6B, 1 per loop |
| `q17b` | Qwen/Qwen3-1.7B | Qwen3-1.7B, 1 and 8 per loop |
| `q4bi` | Qwen/Qwen3-4B-Instruct-2507 | Qwen3-4B, 1 per loop |
| `w4b8` | idopinto/Wonda-Qwen3-4B-Instruct-2507-V2-gt2-e2 | Wonda Qwen3-4B, 8 per loop |
| `wonda06` | idopinto/Wonda-Qwen3-0.6B-nt-V2-gt2-e2 | Wonda Qwen3-0.6B, 8 per loop |
| `llama32_1b` | unsloth/Llama-3.2-1B-Instruct (ungated copy of Meta's weights, same SHA-256) | Llama-3.2-1B, 8 per loop |
| `qwen25coder15` | Qwen/Qwen2.5-Coder-1.5B-Instruct | Qwen2.5-Coder-1.5B, 8 per loop |

The 11 November runs (first four rows of the results table) were sampled with vLLM, as
`make generate` does. The base models and Wonda Qwen3-0.6B were sampled on a second machine with
llama.cpp's `llama-server` from F16 GGUF conversions (`experiments/nov23/x_lake/lake/gen_lake.py`),
with the same prompt and sampling settings. Sampling is random, so a new run gives new answers and
slightly different counts; the committed candidate and verdict files are the ones the tables use.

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
Makefile              entry points (make help)
models.json           the seven models, Hugging Face ids and revisions
requirements.txt      Python packages for .venv (grading, tables, figures, model download)
requirements-gen.txt  vLLM for .venv-gen (sampling)
src/paths.py          where the external tools live (override the folder with IGG_THIRD_PARTY)
src/queries.py        builds the correctness and sufficiency queries (uses Wonda's AstProgram)
src/cheap_grader.py   ESBMC bounded check, flags and verdict parsing
src/full_grader.py    UAutomizer wrapper
src/generate.py       samples candidate invariants from a model served by vLLM
src/run_cheap.py      bounded check over a candidates file, at several bounds
src/run_full.py       UAutomizer over a candidates file
src/analyze.py        joins both verdicts, counts disagreements, writes results/ (11 November data)
src/final_tables.py   final tables for every model run, writes results/final/summary.{md,json}, tables.tex
src/final_figures.py  the three final figures from results/final/summary.json
scripts/setup.sh      Wonda submodule, ESBMC, UAutomizer, Python environments (make setup)
scripts/download_models.py  models from models.json into the Hugging Face cache (make models)
scripts/check_setup.py      smoke test of both verifiers (make check)
scripts/gen_batch.sh  serve one model, sample, stop the server (make generate)
scripts/summarize_run.py    first-look counts for a new run in runs/<tag>/ (make grade)
scripts/demo_one.py   grades one (loop, invariant) pair with both tools at chosen bounds
scripts/show_query.py prints the C file for one candidate
scripts/import_prior_runs.py   one-off import of the candidates graded on 2026-11-10
data/instances.json   362 loops from 219 InvBench programs (from the Wonda evaluation set)
data/candidates*.jsonl  sampled invariants; batch 1 already carries UAutomizer verdicts
results/              raw verdicts (jsonl), summary tables, examples, figure
results/final/        final tables and figures for all eight model runs
experiments/          follow-up runs and their notes (see experiments/README.md)
docs/                 LaTeX write-up
third_party/wonda     git submodule: github.com/idopinto/wonda at 678ab76
third_party/esbmc, third_party/uautomizer   downloaded by make setup (not in git)
runs/                 new runs and scratch files (not in git)
```

## Reproduce the 11 November grading by hand

```bash
make setup
cd src
../.venv/bin/python run_cheap.py ../data/candidates.jsonl ../results/cheap_single.jsonl
../.venv/bin/python run_full.py  ../data/candidates_w4b8.jsonl ../results/full_w4b8.jsonl
../.venv/bin/python run_cheap.py ../data/candidates_w4b8.jsonl ../results/cheap_w4b8.jsonl
../.venv/bin/python analyze.py
```

The runners append and skip finished pairs, so on a clone that already has the result files they
do nothing; move the files aside to regrade from scratch.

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
