"""Download the models listed in models.json from Hugging Face, at the recorded revisions.

usage: .venv/bin/python scripts/download_models.py              all seven models (about 29 GB)
       .venv/bin/python scripts/download_models.py q06b wonda06  only these tags
       .venv/bin/python scripts/download_models.py --list       show tags, sizes, revisions

Files go to the standard Hugging Face cache (~/.cache/huggingface/hub, or $HF_HOME), which is
where vLLM looks, so scripts/gen_batch.sh finds them without a path. No token is needed: every
model in the list is ungated. Re-running skips files that are already complete.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = json.load(open(ROOT / "models.json"))["models"]
BY_TAG = {m["tag"]: m for m in MODELS}

args = sys.argv[1:]
if "--list" in args or "-h" in args or "--help" in args:
    print(__doc__)
    for m in MODELS:
        print(f"  {m['tag']:14} {m['size_gb']:5.1f} GB  {m['hf']}@{m['revision'][:8]}  {', '.join(m['runs'])}")
    sys.exit(0)

unknown = [a for a in args if a not in BY_TAG]
if unknown:
    sys.exit(f"unknown tag(s) {unknown}; known: {', '.join(BY_TAG)}")
todo = [BY_TAG[a] for a in args] if args else MODELS

from huggingface_hub import snapshot_download  # noqa: E402

print(f"downloading {len(todo)} model(s), about {sum(m['size_gb'] for m in todo):.1f} GB")
for m in todo:
    print(f"==> {m['hf']} @ {m['revision'][:8]}", flush=True)
    # weights, config, tokenizer and chat template; skip other formats (e.g. GGUF, original/*.pth)
    path = snapshot_download(m["hf"], revision=m["revision"],
                             allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.jinja"])
    print(f"    {path}")
print("done")
