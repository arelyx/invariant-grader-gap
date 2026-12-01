#!/bin/bash
# check the lake copy on 30 pairs with known verdicts (both tools, repo runners, 4+4 workers)
G=~/cse216_igg; export PATH=$G/bin:$PATH; cd $G/invariant-grader-gap/src
echo $$ > $G/pids/check.pid
$G/venv/bin/python run_cheap.py $G/check/check30_candidates.jsonl $G/check/cheap_check.jsonl 1,2,5,10,20,50 4 30 > $G/logs/check_cheap.log 2>&1 &
$G/venv/bin/python run_full.py $G/check/check30_candidates.jsonl $G/check/full_check.jsonl 4 > $G/logs/check_full.log 2>&1 &
wait; touch $G/check/check.done; rm -f $G/pids/check.pid
