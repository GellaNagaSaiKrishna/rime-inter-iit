#!/usr/bin/env bash
# Full Part 3 baseline on the dev set. Needs a GPU with >=16 GB (Kaggle 2xT4 / L4 / A100).
# Usage: bash run_baseline.sh <ref_wav> "<ref transcript>" [tts=indicf5|part2]
set -euo pipefail
REF_WAV=$1; REF_TEXT=$2; TTS=${3:-indicf5}
cd "$(dirname "$0")"
python dev_set/make_dev_set.py
# 1) prompted-LLM rewrite (Appendix C, frozen)
python rewrite.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/baseline_rewrites.jsonl
# 2) text-level proxy (upper bound before TTS) + raw-text reference row
python score.py --dev dev_set/*.jsonl --hyp outputs/baseline_rewrites.jsonl --field rewrite --tag baseline_text --out outputs
python score.py --dev dev_set/*.jsonl --hyp outputs/baseline_rewrites.jsonl --field raw     --tag rawtext_text  --out outputs
# 3) voice system reads the rewrite unchanged
python synthesize.py --rewrites outputs/baseline_rewrites.jsonl --ref_wav "$REF_WAV" --ref_text "$REF_TEXT" \
       --out_dir outputs/baseline_wavs --tts "$TTS"
# 4) ASR -> audio-level proxy
python transcribe.py --wav_dir outputs/baseline_wavs --out outputs/baseline_asr.jsonl
python score.py --dev dev_set/*.jsonl --hyp outputs/baseline_asr.jsonl --field asr --tag baseline_audio --out outputs
python make_results.py outputs
