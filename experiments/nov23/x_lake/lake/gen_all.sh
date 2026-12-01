#!/bin/bash
# Run under: setsid nohup flock -n ~/llm/gpu.lock bash ~/cse216_igg/gen_all.sh >> ~/cse216_igg/logs/gen_all.log 2>&1 &
# Holds the owner's GPU lock for as long as any of our servers runs. One queue per card.
G=~/cse216_igg
echo $$ > $G/pids/gen_all.pid
bash $G/gen_queue.sh CUDA0 8091 \
  "gemma4e2b|gemma-4-E2B-it-qat-UD-Q4_K_XL.gguf|gemma-4-E2B-it-qat-UD-Q4_K_XL|4|" \
  "ministral3_3b|Ministral-3-3B-Instruct-2512-UD-Q4_K_XL.gguf|Ministral-3-3B-Instruct-2512-UD-Q4_K_XL|2|" &
q0=$!
bash $G/gen_queue.sh CUDA1 8092 \
  "granite41_3b|granite-4.1-3b-UD-Q4_K_XL.gguf|granite-4.1-3b-UD-Q4_K_XL|2|" \
  "nemotron3n4b|NVIDIA-Nemotron-3-Nano-4B-IQ4_XS.gguf|NVIDIA-Nemotron-3-Nano-4B-IQ4_XS|4|" \
  "qwen35_4b|Qwen3.5-4B-IQ4_XS.gguf|Qwen3.5-4B-IQ4_XS|2|" &
q1=$!
echo "queue pids $q0 $q1"
wait $q0 $q1
echo "$(date) all generation queues finished"
rm -f $G/pids/gen_all.pid
