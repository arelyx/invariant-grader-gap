# x_lake status (second model family on machine `lake`)

Last update: 2026-11-23 22:12 PST (lake clock)

## Plan (changed at 19:36 by the coordinator)
The first four models (4-bit quantised builds already on lake) are dropped from the main results.
What they produced is kept, ungraded, in `~/cse216_igg/out/side_check_quantised/` on lake
(copies in `results/side_check_quantised/` here): granite41_3b complete (1448 rows, 4 per loop),
gemma4e2b partial (176 rows), nemotron3n4b partial. Their grading was stopped after a few minutes;
the partial `cheap_/full_granite41_3b.jsonl` files sit in the same subfolder and are not used.

New models, full precision (F16 GGUF converted from the official 16-bit safetensors), 8 samples per loop,
all 362 loops, random loop order seed 0, in this order:
1. `llama32_1b_f16`: meta-llama/Llama-3.2-1B-Instruct. NOT in insight's HF cache (only LICENSE and
   README there; the repo is gated and there is no HF token on either machine). Weights downloaded
   instead from the ungated mirror `unsloth/Llama-3.2-1B-Instruct` @ 5a8abab4a5d6f164389b1079fb721cfab8d7126c,
   whose `model.safetensors` has the same SHA-256 as the official file listed by the HF API for
   meta-llama @ 9213176726f574b556790deb65791e0c5aa438b6 (1ff795ff...8538f). Tokenizer/template files are the mirror's.
2. `qwen25coder15_f16`: Qwen/Qwen2.5-Coder-1.5B-Instruct @ 2e1fd397ee46e1388853d2af2c993145b0f1098a (downloaded on lake).
3. `qwen3_17b_f16`: Qwen/Qwen3-1.7B @ 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e (insight's cache; SHA-256 match). Calibration run.

Conversion: on insight (lake has no pip), `convert/venv` (CPU-only torch 2.11.0, transformers 4.57.6,
gguf-py from llama.cpp b11516), one process under `taskset -c 8-15,24-31`:
`python llama.cpp-b11516/convert_hf_to_gguf.py <snapshot> --outtype f16 --outfile gguf/<name>-F16.gguf`.
GGUFs go to `~/cse216_igg/gguf/` on lake.

## State at 22:12 (lake clock)
- llama32_1b_f16: generated (2,896) and fully graded (ESBMC, UAutomizer, 2x re-runs). Copied to `results/`.
- qwen25coder15_f16: generated (2,896, 2,764 valid). ESBMC grading nearly done (8,037 rows), UAutomizer
  started 22:10 (50 pairs done); expect roughly 1 to 1.5 h, then the TIMEOUT re-runs.
- qwen3_17b_f16: generating (1,840 of 2,896 at 22:11, about 70 rows/min); one llama-server split over
  both cards on 127.0.0.1:8091. Grading of it starts as rows arrive and continues after the Coder model.
- The GPU server is stopped automatically by `gen_new.sh` when Qwen3 generation ends; `flock` then
  releases `~/llm/gpu.lock`.

## PIDs on lake (22:12)
- `flock -n ~/llm/gpu.lock bash gen_new.sh ...`: flock 2024813, gen_new 2024815
- llama-server (Qwen3-1.7B F16): 2203554 (`pids/server_qwen3_17b_f16_8091.pid`)
- grading pipes: cheap 2037224 (2 ESBMC workers), full 2037225 (4 UAutomizer workers)
- memlog 1969096 (stop it at the end: `kill 1969096`)

## How to collect
On insight:
```
cd /home/arelyx/cse216-project/experiments/nov23/x_lake
ssh -o BatchMode=yes lake 'ls ~/cse216_igg/out/*.done'      # done when all 9 markers exist (gen/cheap/full x 3)
rsync -a --exclude 'snap_*' --exclude side_check_quantised lake:cse216_igg/out/ results/
rsync -a lake:cse216_igg/logs/ lake_logs/
taskset -c 8-15,24-31 /home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python analyze_lake.py
python3 inspect_raw.py qwen3_17b_f16     # 20 raw answers, invalid reasons
```
`analysis.md` then has all tables, including the Qwen3-1.7B calibration table.
Afterwards on lake: `kill 1969096` (memlog); check `nvidia-smi` shows no llama-server and
`flock -n ~/llm/gpu.lock true && echo free`.

## 30-pair copy check (done)
ESBMC 30/30 identical at all 6 bounds; UAutomizer 29/30 identical, 1 TIMEOUT at 120 s under load
(recorded TRUE; TRUE in 65.9 s when re-run alone at 240 s). `check/check.ok` written.

## How to resume after anything dies
All stages skip finished work. On lake, `cd ~/cse216_igg`, then (generation only if `pids/gen_new.pid`
is absent and some `out/<tag>.gen.done` is missing; grading only if `pids/grade_*.pid` processes are gone):
```
setsid nohup flock -n ~/llm/gpu.lock bash ~/cse216_igg/gen_new.sh llama32_1b_f16 qwen25coder15_f16 qwen3_17b_f16 >> logs/gen_new.log 2>&1 < /dev/null &
setsid nohup bash grade_pipe.sh cheap 2 >> logs/grade_cheap.log 2>&1 < /dev/null &
setsid nohup bash grade_pipe.sh full 4  >> logs/grade_full.log 2>&1 < /dev/null &
```
A loop's generation rows are written only when all 8 samples are back.

## How to stop cleanly
Kill by PID, one PID per command, never by name:
1. `cat ~/cse216_igg/pids/*.pid`; `ps -o pid,ppid,pgid,args -u arelyx` to see the tree.
2. Generation: `kill <gen_new pid>`, then `kill <python gen_lake pid>`, then each `kill <server pid>`
   (`pids/server_*.pid`), then `kill <flock pid>` if still there. Check `nvidia-smi` shows no llama-server.
3. Grading: `kill <grade_pipe pid>` (both), then the `run_cheap.py`/`run_full.py` PIDs, then any
   leftover `esbmc` / `Ultimate.py` PID (each is its own process group).
