#!/bin/bash
# Download the FLEURS hi/ta/en dev and test splits used in phase 2 (about 1.5 GB) from google/fleurs on Hugging Face.
# usage: bash fetch_fleurs.sh <out dir>   ->  <out>/{hi_in,ta_in,en_us}/{dev,test}.tsv and .../{dev,test}/*.wav
set -euo pipefail
OUT=$1
for sp in test dev; do for l in hi_in ta_in en_us; do
  mkdir -p "$OUT/$l"
  curl -sSL --fail -o "$OUT/$l/$sp.tsv" "https://huggingface.co/datasets/google/fleurs/resolve/main/data/$l/$sp.tsv"
  curl -sSL --fail -o "$OUT/$l/$sp.tar.gz" "https://huggingface.co/datasets/google/fleurs/resolve/main/data/$l/audio/$sp.tar.gz"
  tar xzf "$OUT/$l/$sp.tar.gz" -C "$OUT/$l" && rm "$OUT/$l/$sp.tar.gz"
  echo "done $l $sp"
done; done
