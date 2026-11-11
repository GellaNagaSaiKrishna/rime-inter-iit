#!/bin/bash
# Phase 2 pipeline: dev set -> INLP language projection -> synthesis -> best-of-4 -> evaluation.
# usage: bash run_phase2.sh <fleurs dir> <own wav dir> <own transcripts.csv> <work dir>
# FLEURS layout: <fleurs>/{hi_in,ta_in,en_us}/{dev,test}.tsv and .../{dev,test}/*.wav (google/fleurs on Hugging Face).
set -euo pipefail
FL=$1; OWN=$2; TR=$3; W=$4
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python}
mkdir -p "$W" "$HERE/results"
$PY "$HERE/build_dev.py" --fleurs "$FL" --own-wav "$OWN" --own-transcripts "$TR" --out "$W/dev_manifest.csv"
$PY "$HERE/inlp.py" --fleurs "$FL" --out "$W/inlp"
# Fixed rule: K = fewest iterations with held-out language-ID accuracy <= chance + 0.05 (else the last); light = 1.
K=$($PY -c "
import json; s=json.load(open('$W/inlp/inlp_stats.json')); c=s['chance_lang']
ks=[i['k'] for i in s['iters'] if i['k']>0 and i['lang_acc']<=c+0.05]
print(ks[0] if ks else s['iters'][-1]['k'])")
echo "K=$K"
$PY "$HERE/synth2.py" --manifest "$W/dev_manifest.csv" --inlp "$W/inlp/inlp.npz" --kfull "$K" --klight 1 --out "$W/gen"
$PY "$HERE/rerank2.py" --manifest "$W/dev_manifest.csv" --gen "$W/gen" --names "baseline,inlp$K"
$PY "$HERE/eval2.py" --manifest "$W/dev_manifest.csv" --gen "$W/gen" --out "$HERE/results" \
  --systems "baseline_k0,inlp1_k0,inlp${K}_k0,icl_k0,preset_k0,baseline_bo4,inlp${K}_bo4"
cp "$W/dev_manifest.csv" "$W/inlp/inlp_stats.json" "$W/gen/prompts.json" "$HERE/results/"
