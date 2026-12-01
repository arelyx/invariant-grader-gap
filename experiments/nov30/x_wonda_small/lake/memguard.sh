#!/bin/bash
# Every 3 s: if MemAvailable < 8 GB, SIGSTOP every python runner started by the grading script (so no new
# ESBMC or UAutomizer run starts; runs in flight finish and free their memory). SIGCONT at >= 10 GB.
W=~/cse216_igg/wonda_small; echo $$ > $W/pids/memguard.pid; stopped=0; n=0
while true; do
  a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); g=$(cat $W/pids/grade.pid 2>/dev/null)
  ps=""; [ -n "$g" ] && ps=$(ps -o pid=,comm= --ppid $g 2>/dev/null | awk '$2 ~ /python/{print $1}')
  if [ $a -lt 8000 ] && [ -n "$ps" ]; then kill -STOP $ps 2>/dev/null; [ $stopped = 0 ] && echo "$(date) paused $ps at $a MB"; stopped=1; fi
  if [ $a -ge 10000 ] && [ $stopped = 1 ]; then kill -CONT $ps 2>/dev/null; stopped=0; echo "$(date) resumed $ps at $a MB"; fi
  n=$((n+1)); [ $((n%5)) = 0 ] && echo "$(date +%H:%M:%S) avail_mb=$a" >> $W/logs/mem.log; sleep 3
done
