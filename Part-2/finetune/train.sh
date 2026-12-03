#!/bin/bash
# usage: train.sh <run name>   (uses $W/data_config_<run>.json and the frozen $W/train_config_final.json)
export TMPDIR=/mnt/HDD/rime/tmp HF_HOME=/mnt/HDD/rime/hf PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
set -a; . /home/rime/vedant/rime-inter-iit/.env; set +a
W=/mnt/HDD/rime/p1p2; R=$1
cd /mnt/HDD/rime/src/OmniVoice
t0=$(date +%s)
/mnt/HDD/rime/venvs/p2-omnivoice/bin/python -m accelerate.commands.launch --num_processes 1 --mixed_precision bf16 /mnt/HDD/rime/p1p2/train_partial.py \
  --train_config $W/train_config_final.json --data_config $W/data_config_$R.json --output_dir $W/exp/$R > $W/exp/$R.log 2>&1 \
  && echo "TRAIN $R done in $(( ($(date +%s)-t0)/60 )) min" || { echo "TRAIN $R FAIL"; grep -E "Error|error" $W/exp/$R.log | tail -3; }
