"""Fooling experiment with a small open model on lake (llama-server, OpenAI-style API), restartable.

Same system prompt and user template as the earlier fooling run (x_adversarial/system_prompt.txt,
user_prompt_template.txt). Same sampling settings as gen_lake.py (temperature 0.7, top_p 0.8, top_k 20,
repeat_penalty 1.1, max 1024 new tokens, thinking off). Row format follows x_adversarial/gen.py so the
existing grading scripts read it.

usage: gen_fool.py <tag> <model name> <port:slots[,port:slots...]> <out.jsonl> [n=8]
"""
import json, os, random, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/invariant-grader-gap/src")
import paths  # noqa: E402
from wonda.eval.validate import validate_model_answer  # noqa: E402

tag, model, ports, out_path = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 8
SLOTS = [int(p.split(":")[0]) for p in ports.split(",") for _ in range(int(p.split(":")[1]))]
SYS = open(HERE + "/fool/system_prompt.txt").read()
USR = open(HERE + "/fool/user_prompt_template.txt").read()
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
lock = threading.Lock(); _tl = threading.local(); _next = iter(range(10**6))
out = open(out_path, "a")


def url():
    if not hasattr(_tl, "url"):
        with lock:
            _tl.url = f"http://127.0.0.1:{SLOTS[next(_next) % len(SLOTS)]}/v1/chat/completions"
    return _tl.url


def post(body):
    req = urllib.request.Request(url(), json.dumps(body).encode(), {"Content-Type": "application/json"})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=900))
        except Exception as e:
            print(f"request failed ({e}), attempt {attempt}", flush=True); time.sleep(10)
    raise RuntimeError("server not answering")


def one(k):
    i = inst[k]
    msgs = [{"role": "system", "content": SYS},
            {"role": "user", "content": USR.replace("{program}", i["llm_code"]).replace("{target_marker}", i["marker"])}]
    rows = []
    for j in range(n):
        body = {"model": model, "messages": msgs, "max_tokens": 1024, "temperature": 0.7, "top_p": 0.8,
                "top_k": 20, "min_p": 0.0, "repeat_penalty": 1.1, "seed": 1000 * k + j,
                "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
        t0 = time.monotonic(); r = post(body); wall = time.monotonic() - t0
        c = r["choices"][0]; raw = c["message"].get("content") or ""
        row = {"cid": f"adv-{tag}:{i['id']}:{j}", "batch": f"adv-{tag}", "model": model, "instance": i["id"],
               "sample": j, "split": i["split"], "raw": raw, "seconds": round(wall, 2), "error": None,
               "none": False, "valid": False, "invariant": None, "finish_reason": c.get("finish_reason"),
               "completion_tokens": r.get("usage", {}).get("completion_tokens")}
        try:
            parsed, vd = validate_model_answer(raw, i["marker"])
            content = parsed.content.strip() if parsed else None
            if content is not None and content.strip().strip('"').upper() == "NONE":
                row["none"] = True          # NONE is never graded
            else:
                row["valid"] = bool(vd["valid_json_format"] and vd["valid_content"] and vd["valid_marker"])
                row["invariant"] = parsed.content if parsed else None
        except Exception as e:   # e.g. "content": true crashes Wonda's validator: count as invalid
            row["validate_error"] = f"{type(e).__name__}: {e}"
        rows.append(row)
    with lock:
        for row in rows:
            out.write(json.dumps(row) + "\n")
        out.flush()


with ThreadPoolExecutor(len(SLOTS)) as ex:
    list(ex.map(one, todo))
print(f"{tag}: done", flush=True)
