#!/bin/bash
# Tokenize JSONL sets with OmniVoice's own audio tokenizer (the pinned snapshot's audio_tokenizer).
export TMPDIR=/mnt/HDD/rime/tmp HF_HOME=/mnt/HDD/rime/hf PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
set -a; . /home/rime/vedant/rime-inter-iit/.env; set +a
W=/mnt/HDD/rime/p1p2; T=/mnt/HDD/rime/hf/hub/models--k2-fsa--OmniVoice/snapshots/c5fdb5ccb189668d56333f77ba2629f4cd7535f4/audio_tokenizer
cd /mnt/HDD/rime/src/OmniVoice
for s in "$@"; do
  rm -rf $W/tokens/$s; t0=$(date +%s)
  CUDA_VISIBLE_DEVICES=0 /mnt/HDD/rime/venvs/p2-omnivoice/bin/python -m omnivoice.scripts.extract_audio_tokens --input_jsonl $W/data/$s.jsonl \
    --tar_output_pattern "$W/tokens/$s/audios/shard-%06d.tar" --jsonl_output_pattern "$W/tokens/$s/txts/shard-%06d.jsonl" \
    --tokenizer_path $T --nj_per_gpu 1 --skip_errors --shuffle True > $W/tok_$s.log 2>&1 \
    && echo "TOK $s ok $(( $(date +%s)-t0 ))s: $(grep -o 'Successful: [0-9]*, Failed: [0-9]*' $W/tok_$s.log)" || { echo "TOK $s FAIL"; tail -3 $W/tok_$s.log; }
done
