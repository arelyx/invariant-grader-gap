#!/bin/bash
# Stop everything this run started, by PID: the PIDs in pids/*.pid and all their descendants.
W=~/cse216_igg/wonda_small; all=()
tree() { all+=($1); for c in $(ps -o pid= --ppid $1); do tree $c; done; }
for f in $W/pids/*.pid; do [ -e $f ] && p=$(cat $f) && kill -0 $p 2>/dev/null && tree $p; done
echo "killing: ${all[*]}"
for p in "${all[@]}"; do kill -CONT $p 2>/dev/null; kill $p 2>/dev/null; done; sleep 3
for p in "${all[@]}"; do kill -0 $p 2>/dev/null && kill -9 $p 2>/dev/null; done
rm -f $W/pids/*.pid
