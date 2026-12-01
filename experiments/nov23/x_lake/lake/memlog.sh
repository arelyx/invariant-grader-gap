#!/bin/bash
# log memory, load and tool process counts every 60 s
G=~/cse216_igg; echo $$ > $G/pids/memlog.pid
while true; do
  echo "$(date +%H:%M:%S) $(free -m | awk '/Mem:/{print "avail_MB="$7}') load=$(cut -d' ' -f1 /proc/loadavg) esbmc=$(pgrep -c -u $USER -x esbmc) java=$(pgrep -c -u $USER -x java)" >> $G/logs/mem.log
  sleep 60
done
