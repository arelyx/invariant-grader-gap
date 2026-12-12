#!/bin/bash
# usage: run23.sh <config-name or default>; runs UA on queries23/*.c, skipping finished ones
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)  # repository root
X=$IGG_REPO/experiments/nov23/x_pointer; v=$1; cd $X
for f in queries23/p*.c; do n=$(basename $f .c); o=ua23_$v/$n
  [ -f $o/stdout.txt ] && grep -q "^Result:" $o/stdout.txt && continue
  if [ $v = default ]; then $IGG_REPO/.venv/bin/python run_tools.py ua $f $o
  else $IGG_REPO/.venv/bin/python run_tools.py ua $f $o --config $X/configs/samebase_$v; rm -f boogie_dump/$v/out.bpl; fi
done
