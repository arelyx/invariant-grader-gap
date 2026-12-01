#!/bin/bash
# smoke.sh <CUDAx> <port> <gguf> <tag> [extra]: start server, 6 requests on 3 loops, stop server
G=~/cse216_igg; source ~/llm/bin/env-mmq.sh; mkdir -p $G/smoke
dev=$1; port=$2; gguf=$3; tag=$4; extra=$5
llama-server -m ~/llm/models/$gguf -dev $dev -ngl 99 -c 10240 -np 2 -fa on --jinja --reasoning-format none --host 127.0.0.1 --port $port $extra > $G/smoke/server_$tag.log 2>&1 &
spid=$!; echo $spid > $G/smoke/$tag.pid
for i in $(seq 1 90); do sleep 2; kill -0 $spid 2>/dev/null || break; curl -sf http://127.0.0.1:$port/health >/dev/null && break; done
nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv > $G/smoke/gpumem_$tag.txt
python3 - $port $tag <<'PY'
import json, sys, random, urllib.request
sys.path.insert(0, "/home/arelyx/cse216_igg/invariant-grader-gap/src")
port, tag = sys.argv[1], sys.argv[2]
import importlib.util
inst = json.load(open("/home/arelyx/cse216_igg/invariant-grader-gap/data/instances.json"))
def yb(path, key):
    out, on = [], False
    for ln in open(path).read().split("\n"):
        if ln.startswith(key + ":"): on = True; continue
        if on:
            if ln and not ln.startswith(" "): break
            out.append(ln)
    ind = min(len(l) - len(l.lstrip()) for l in out if l.strip())
    return "\n".join(l[ind:] for l in out).rstrip("\n") + "\n"
P = "/home/arelyx/cse216_igg/invariant-grader-gap/third_party/wonda/configs/eval/prompts/wonda.yaml"
S, U = yb(P, "per_marker_system_prompt"), yb(P, "per_marker_user_prompt_template")
order = list(range(len(inst))); random.Random(0).shuffle(order)
res = []
for k in order[:3]:
    i = inst[k]
    for j in range(2):
        body = {"messages": [{"role": "system", "content": S}, {"role": "user", "content": U.format(program=i["llm_code"], target_marker=i["marker"])}],
                "max_tokens": 1024, "temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "repeat_penalty": 1.1, "seed": j,
                "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600))
        res.append({"instance": i["id"], "marker": i["marker"], "resp": r})
json.dump(res, open(f"/home/arelyx/cse216_igg/smoke/{tag}.json", "w"), indent=1)
PY
kill $spid
