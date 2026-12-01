#!/bin/bash
# wait until the given runner PIDs have exited, then start the grading pipes with new worker counts
G=~/cse216_igg; cw=$1; fw=$2; shift 2
for p in "$@"; do while kill -0 $p 2>/dev/null; do sleep 10; done; done
cd $G
setsid nohup bash grade_pipe.sh cheap $cw >> logs/grade_cheap.log 2>&1 < /dev/null &
setsid nohup bash grade_pipe.sh full $fw >> logs/grade_full.log 2>&1 < /dev/null &
echo "$(date) pipes restarted cheap=$cw full=$fw"
