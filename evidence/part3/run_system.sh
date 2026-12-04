#!/usr/bin/env bash
# Steps 1-4 of Part3/run_final.sh (system side); step 2 uses infer_frontend_guarded.py (post-freeze wrapper).
set -euo pipefail
cd /mnt/HDD/rime/vedant-repos/frozen/Part3
export PATH=/mnt/HDD/rime/venvs/part3/bin:$PATH HF_HOME=/mnt/HDD/rime/hf TMPDIR=/mnt/HDD/rime/tmp
OUT=/mnt/HDD/rime/p3run/eval
IN=/mnt/HDD/rime/p3run/inputs/replies_converted.csv
REF=/home/rime/vedant/outputs/part3/speaker/5709_spk2.wav
VOICE_PY=/mnt/HDD/rime/venvs/p2-omnivoice/bin/python
VOICE_CKPT=/mnt/HDD/rime/p1p2/exp/v1/checkpoint-600
mkdir -p "$OUT"
python prepare_inputs.py --inputs $IN --out "$OUT/inputs.jsonl"
python infer_frontend_guarded.py --adapter lora_out --inputs "$OUT/inputs.jsonl" --out "$OUT/system_rewrites.jsonl"
python ref_speaker.py --ref_wav "$REF" --out "$OUT/ref.json"
"$VOICE_PY" synthesize.py --rewrites "$OUT/system_rewrites.jsonl" --ref_json "$OUT/ref.json" \
    --out_dir "$OUT/part3/system" --tts omnivoice --voice_ckpt "$VOICE_CKPT"
echo SYSTEM_DONE
