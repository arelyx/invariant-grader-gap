# Wonda Qwen3-0.6B on lake, 30 November (partial run, stopped at 18:49)

AI-drafted working notes, not text for the course report. This was a 35-minute attempt at the
unrun option of the 17 November plan ("Wonda's 0.6B and 1.7B"). It is incomplete; read the
coverage section before using any number.

## Which models exist

Public Hugging Face API, `https://huggingface.co/api/models?author=idopinto` (43 models, 18:15):

- 0.6B: `idopinto/Wonda-Qwen3-0.6B-nt-V2-gt2-e2` exists (also `...-nt-V0-e2`, `...-nt-V1-e2`). The
  `V2-gt2-e2` name matches the 4B model of the 11 November data. Used here, revision
  `6e8d59cc949d4eaf95d5d6240c0aefbb5eb9f9cb`.
- 1.7B: no model named `Wonda-Qwen3-1.7B...`. The only 1.7B fine-tune is
  `idopinto/qwen3-1.7b-nt-gen-inv-sft-v2.2-latest`, an earlier-named checkpoint. Not run (no time).

## What was run

- Download on insight (`convert/dl_ranges.sh`, generic client, no token). `model.safetensors`
  SHA-256 `1fc9546a...6968d6`, equal to the hash the HF API lists. Hashes in `convert/hf_SHA256SUMS`.
- Conversion on insight, pinned to 8 threads: fresh uv environment (Python 3.13, torch 2.11.0+cpu,
  transformers 4.57.6, numpy 2.2.6), then
  `venv/bin/python nov23/x_lake/convert/llama.cpp-b11516/convert_hf_to_gguf.py hf --outtype f16 --outfile gguf/Wonda-Qwen3-0.6B-nt-V2-gt2-e2-F16.gguf`
  (`convert/conv.log`). Source weights are bfloat16, the GGUF is float16, 1,198,182,112 bytes,
  SHA-256 in `convert/gguf_SHA256SUMS`; lake's copy has the same hash.
- Generation on lake (`lake/gen.sh`, under `flock ~/llm/gpu.lock`): one copy of the model per card,
  4 slots on card 0 and 3 on card 1, `-c slots*5120`. A first start with 8 slots per card failed
  because the context memory did not fit on a 4 GB card. Same generator as the three base models
  (`~/cse216_igg/gen_lake.py`: Wonda's prompts, temperature 0.7, top_p 0.8, top_k 20, repeat
  penalty 1.1, max 1024 tokens, thinking off, 8 answers per loop). 18:19:53 to 18:26:57.
- Grading on lake with the repo's `run_cheap.py` (30 s) and `run_full.py` (30 s easy, 120 s hard).
  The order was changed twice under time pressure (`lake/grade.sh`, then `grade2.sh`, then
  `grade3.sh`, which is the one that produced most rows): ESBMC at bounds 1, 2, 5, 10 on every
  usable answer; then UAutomizer on the answers accepted at bound 10; bounds 20 and 50 in parallel
  (carried verdicts written for answers rejected or timed out at 10, as `run_cheap.py` does).

## Coverage (output of `analyze.py`, in `analyze_out.txt`)

- Answers: 2,896 of 2,896, all 362 loops. Usable: 2,875. Distinct (loop, invariant) pairs: 2,382.
- ESBMC bounds 1, 2, 5, 10: complete, 2,875 of 2,875. At bound 10: 811 accept, 1,836 reject,
  78 timeout, 150 error (not inspected).
- ESBMC bounds 20 and 50: incomplete. 2,020 of 2,875 answers have all six bounds. 853 answers
  have no row at bound 20 and 855 none at bound 50; they are among the 961 answers that were
  accepted or gave an error at bound 10. I paused that runner at 18:40 to give UAutomizer the
  processor.
- UAutomizer on the 811 answers accepted at bound 10 (542 distinct pairs): 702 answers have a row:
  642 proved, 1 refuted, 41 timeout, 18 error. 109 answers were never run.
- UAutomizer on the other 2,064 usable answers: not run at all.

## Result, with its limits

Of the 643 accepted-at-10 answers that UAutomizer decided, 1 is refuted: `0 <= bcki` on
`sll-buckets-2_3`, loop 4, where `bcki` is a pointer. That is the undefined pointer comparison of
`nov23/x_pointer` (the same program has 8 of the 23 set-aside cases), not a late failure. So no
late failure was found among the decided ones.

What this does not give:

- No rate. The denominator "wrong invariants" needs UAutomizer on the 2,064 answers that were not
  accepted at bound 10, and none of those was run.
- The numerator is not final either: 168 accepted answers are undecided (109 not run, 41 timeout,
  18 error), and the ones not run are the last in file order, mostly on harder programs.
- The UAutomizer timeouts are inflated by load. Lake's load average was 20 to 36 on 12 threads
  while it ran, and 3 pairs that were run twice by mistake came back TIMEOUT once and TRUE once.
  None of the timeouts was rerun.

## What went wrong on the way

- 18:25: lake's available memory fell to about 1.3 GB for under a minute. The two llama-servers
  held 8.6 GB of main memory each (their prompt cache) and 8 ESBMC runs were at about 2.2 GB each.
  I paused the ESBMC runner, memory recovered to 11 GB within 20 s, and I restarted grading with
  fewer workers and a guard that checks every 3 s (`lake/memguard.sh`). The guard paused the runner
  once more, at 18:26:49 (7.7 GB), until the servers exited.
- 18:29 to 18:35: I started a second UAutomizer runner early on the 430 accepted answers known at
  that point. The main runner then started on the same list, so about 29 pairs were run twice. I
  stopped the early runner at 18:35. `analyze.py` keeps a decided verdict when a pair has two rows.
- While killing a slow download I matched my own shell with `pgrep -f` and killed it. Nothing else
  was affected.

## State at the end

Stopped at 18:49:19 with `lake/stop.sh` (PIDs from the run's pid files and their children). Checked
afterwards: no llama-server, ESBMC, UAutomizer or runner process of mine on lake, `~/llm/gpu.lock`
free, both cards idle. Left on lake: `~/cse216_igg/wonda_small/` (11 MB) and
`~/cse216_igg/gguf/Wonda-Qwen3-0.6B-nt-V2-gt2-e2-F16.gguf` (1.2 GB). The download, conversion
environment and insight's copy of the GGUF were in the session scratchpad and were deleted at
18:50; the hashes above identify them.

To finish: run `run_cheap.py` again for bounds 20 and 50, `run_full.py` on all 2,896 answers on a
quiet machine (it skips finished pairs, but the 41 timeouts should be rerun too), then
`rerun_timeouts.py`.

## Files

- `results/cand_wonda06_f16.jsonl`, `cheap_wonda06_f16.jsonl`, `full_wonda06_f16.jsonl`: same
  formats as `nov23/x_lake/results/`. `acc10_*.jsonl`, `run2050_*.jsonl`: intermediate lists.
- `lake/`: the scripts as run. `lake_logs/`: generator, grader, memory logs.
- `analyze.py`, `analyze_out.txt`.
