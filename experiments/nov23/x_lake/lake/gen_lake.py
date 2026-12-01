"""Sample candidate invariants from a llama-server (OpenAI-style API), restartable.

Prompt, answer parsing and sampling follow the repo's src/generate.py (Wonda's wonda.yaml prompts,
validate_model_answer, temperature 0.7, top_p 0.8, top_k 20, repetition penalty 1.1, max 1024 new
tokens, thinking off). Differences forced by llama-server: one completion per request, so the n
samples of a loop are sent back to back to the same server (prompt cache reuse); repetition penalty
is llama.cpp's repeat_penalty; min_p is set to 0 explicitly (llama.cpp default is 0.05).

usage: gen_lake.py <tag> <model name> <port:slots[,port:slots...]> <out.jsonl> [n=8]
One worker thread per server slot; each thread stays on one server, so a loop's n requests reuse that slot's prompt.
Loops are visited in random order (random.Random(0).shuffle), so a partial file is an unbiased
subset. A loop's rows are written only once all n samples are back; restart skips finished loops.
"""
import json
import random
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/invariant-grader-gap/src")
import paths  # noqa: E402
from wonda.eval.validate import validate_model_answer  # noqa: E402


def yaml_block(path, key):   # copied from src/generate.py
    out, on = [], False
    for ln in open(path).read().split("\n"):
        if ln.startswith(key + ":"):
            on = True
            continue
        if on:
            if ln and not ln.startswith(" "):
                break
            out.append(ln)
    ind = min(len(l) - len(l.lstrip()) for l in out if l.strip())
    return "\n".join(l[ind:] for l in out).rstrip("\n") + "\n"


tag, model, ports, out_path = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 8
SLOTS = [int(p.split(":")[0]) for p in ports.split(",") for _ in range(int(p.split(":")[1]))]
workers = len(SLOTS)
PROMPTS = paths.WONDA / "configs/eval/prompts/wonda.yaml"
SYS = yaml_block(PROMPTS, "per_marker_system_prompt")
USR = yaml_block(PROMPTS, "per_marker_user_prompt_template")
inst = json.load(open(paths.DATA / "instances.json"))
order = list(range(len(inst)))
random.Random(0).shuffle(order)

done = set()
try:
    for l in open(out_path):
        done.add(json.loads(l)["instance"])
except FileNotFoundError:
    pass
todo = [k for k in order if inst[k]["id"] not in done]
print(f"{tag}: {len(done)} loops done, {len(todo)} to do", flush=True)
lock = threading.Lock()
_tl = threading.local()
_next = iter(range(10**6))


def url():
    if not hasattr(_tl, "url"):
        with lock:
            _tl.url = f"http://127.0.0.1:{SLOTS[next(_next) % len(SLOTS)]}/v1/chat/completions"
    return _tl.url


out = open(out_path, "a")


def post(body):
    req = urllib.request.Request(url(), json.dumps(body).encode(), {"Content-Type": "application/json"})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=900))
        except Exception as e:  # server hiccup: retry, then give up loudly
            print(f"request failed ({e}), attempt {attempt}", flush=True)
            time.sleep(10)
    raise RuntimeError("server not answering")


def one(k):
    i = inst[k]
    msgs = [{"role": "system", "content": SYS},
            {"role": "user", "content": USR.format(program=i["llm_code"], target_marker=i["marker"])}]
    rows = []
    for j in range(n):
        body = {"model": model, "messages": msgs, "max_tokens": 1024, "temperature": 0.7, "top_p": 0.8,
                "top_k": 20, "min_p": 0.0, "repeat_penalty": 1.1, "seed": 1000 * k + j,
                "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
        t0 = time.monotonic()
        r = post(body)
        wall = time.monotonic() - t0
        c = r["choices"][0]
        raw = c["message"].get("content") or ""
        verr = None
        try:
            parsed, vd = validate_model_answer(raw, i["marker"])
            valid = bool(vd["valid_json_format"] and vd["valid_content"] and vd["valid_marker"])
        except Exception as e:   # e.g. "content": true makes Wonda's validator call .strip() on a bool
            parsed, valid, verr = None, False, f"{type(e).__name__}: {e}"
        tm = r.get("timings", {})
        rows.append({"cid": f"{tag}:{i['id']}:{j}", "batch": tag, "model": model, "instance": i["id"],
                     "sample": j, "split": i["split"], "raw": raw, "valid": valid,
                     "invariant": parsed.content if parsed else None,
                     "finish_reason": c.get("finish_reason"),
                     "reasoning": c["message"].get("reasoning_content"),
                     "prompt_tokens": r.get("usage", {}).get("prompt_tokens"),
                     "completion_tokens": r.get("usage", {}).get("completion_tokens"),
                     "cached_tokens": tm.get("cache_n"), "prompt_ms": tm.get("prompt_ms"),
                     "predicted_ms": tm.get("predicted_ms"), "wall_s": round(wall, 2),
                     "server": url(), "validate_error": verr})
    with lock:
        for row in rows:
            out.write(json.dumps(row) + "\n")
        out.flush()


with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print(f"{tag}: done", flush=True)
