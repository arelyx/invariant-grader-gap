#!/bin/bash
# runs the job sets one after the other, 3 ESBMC processes at most
cd /home/arelyx/cse216-project/experiments/nov23/x_loopinv_form
PY=/home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python
for s in "$@"; do
  echo "=== $s start $(date -Is)"
  taskset -c 8-15,24-31 $PY src/batch.py $s 3
  echo "=== $s end $(date -Is)"
done
