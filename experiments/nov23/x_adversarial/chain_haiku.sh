#!/bin/bash
D=/home/arelyx/cse216-project/experiments/nov23/x_adversarial; cd $D
while kill -0 2954716 2>/dev/null; do sleep 10; done
/home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python gen.py haiku 2 gen_haiku.jsonl 4 > gen_haiku.log 2>&1 &
GP=$!; echo haiku gen pid $GP
sleep 60
# grade haiku only after the sonnet pipeline is done, so worker limits hold
while kill -0 3091209 2>/dev/null; do sleep 10; done
./pipeline.sh haiku $GP > pipeline_haiku.log 2>&1
