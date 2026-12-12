#!/bin/bash
# runs the job sets one after the other, 3 ESBMC processes at most
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)  # repository root
cd $IGG_REPO/experiments/nov23/x_loopinv_form
PY=$IGG_REPO/.venv/bin/python
for s in "$@"; do
  echo "=== $s start $(date -Is)"
  taskset -c 8-15,24-31 $PY src/batch.py $s 3
  echo "=== $s end $(date -Is)"
done
