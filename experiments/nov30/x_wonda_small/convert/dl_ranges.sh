#!/bin/bash
cd "$(dirname "$0")/hf"; rm -f model.safetensors part_*
URL="https://huggingface.co/idopinto/Wonda-Qwen3-0.6B-nt-V2-gt2-e2/resolve/6e8d59cc949d4eaf95d5d6240c0aefbb5eb9f9cb/model.safetensors"
N=1192135096; K=12; C=$(( (N+K-1)/K ))
for i in $(seq 0 $((K-1))); do a=$((i*C)); b=$((a+C-1)); [ $b -ge $N ] && b=$((N-1))
  curl -sS -L -f -A "python-requests/2.32" -r $a-$b -o part_$(printf %02d $i) "$URL" &
done; wait
cat part_* > model.safetensors && rm part_*; sha256sum model.safetensors; echo ranges-done
