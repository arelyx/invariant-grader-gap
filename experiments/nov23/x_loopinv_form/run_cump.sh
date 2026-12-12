#!/bin/bash
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)  # repository root
cd $IGG_REPO/experiments/nov23/x_loopinv_form
PY=$IGG_REPO/.venv/bin/python
while kill -0 $(cat out/run_cu.pid) 2>/dev/null; do sleep 5; done
echo "=== Cump start $(date -Is)"
taskset -c 8-15,24-31 $PY src/batch.py Cump 10
echo "=== Cump end $(date -Is)"
