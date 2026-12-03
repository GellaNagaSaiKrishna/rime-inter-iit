#!/bin/bash
# Parallel curl download of every Vaani Maithili shard at the PS revision (resumable, 8 at a time).
set -a; . /home/rime/vedant/rime-inter-iit/.env; set +a
D=/mnt/HDD/rime/vaani/audio/Maithili; mkdir -p $D
R=9e6ed4f94f7060e633cbc500480623ae7521522c
seq -f "%05g" 0 145 | xargs -P 8 -I{} bash -c '
  f="train-{}-of-00146.parquet"; [ -f "'$D'/$f.done" ] && exit 0
  curl -sSL --fail --retry 5 --retry-delay 3 -C - -H "Authorization: Bearer $HF_TOKEN" \
    -o "'$D'/$f.part" "https://huggingface.co/datasets/ARTPARK-IISc/Vaani/resolve/'$R'/audio/Maithili/$f" \
  && mv "'$D'/$f.part" "'$D'/$f" && touch "'$D'/$f.done" && echo "got $f" || echo "FAILED $f"'
echo "DOWNLOAD DONE $(ls $D/*.done | wc -l)/146"
