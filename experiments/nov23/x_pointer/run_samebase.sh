#!/bin/bash
# usage: run_samebase.sh <VALUE>; runs the 6 real queries and the 10 tiny tests with configs/samebase_<VALUE>
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)  # repository root
X=$IGG_REPO/experiments/nov23/x_pointer; v=$1; cd $X
for f in queries/*.c tiny/t*.c; do n=$(basename $f .c); o=ua_samebase_$v/$n
  [ -f $o/stdout.txt ] && grep -q "^Result:" $o/stdout.txt && continue
  $IGG_REPO/.venv/bin/python run_tools.py ua $f $o --config $X/configs/samebase_$v
  [ -f boogie_dump/$v/out.bpl ] && mv boogie_dump/$v/out.bpl boogie_dump/$v/$n.bpl
done
