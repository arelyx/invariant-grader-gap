#!/bin/bash
# usage: ua.sh <case n>  runs UAutomizer as src/full_grader.py does, keeps full output and witness
IGG_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)  # repository root
D=$IGG_REPO/experiments/nov23/x_adversarial/handrerun; U=$IGG_REPO/third_party/uautomizer/UAutomizer-linux
W=$D/ua_case$1; rm -rf $W; mkdir -p $W; cp $D/case$1.c $W/prog.c; cd $W
s=$(date +%s.%N)
PATH=$U:$PATH timeout -s KILL 130 python3 $U/Ultimate.py --spec $IGG_REPO/third_party/wonda/data/properties/unreach-call.prp --architecture 32bit --file prog.c --full-output --witness-dir $W --witness-name w > $D/case$1_ua.txt 2>&1
echo "case$1 $(grep -A1 '^Result:' $D/case$1_ua.txt | tail -n 1) $(echo "$(date +%s.%N)-$s" | bc)s"
