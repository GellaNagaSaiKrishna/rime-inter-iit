#!/usr/bin/env bash
# Part 3 final evaluation run: our system and the baseline on the released replies, in the pooled speaker's voice.
#
#   bash run_final.sh <released_inputs_dir_or_csvs> <pooled_speaker_enrollment.wav> <out_dir>
#
# Needs: lora_out/ (frozen adapter, SHA-256 in freeze.txt), the main env (requirements.txt), the Part 2 voice env
# VOICE_PY (omnivoice 0.2.1) and VOICE_CKPT, the frozen Part 2 checkpoint (v1/checkpoint-600, SHA-256 in freeze.txt).
# The same voice reads our rewrites and the baseline's.
set -euo pipefail
cd "$(dirname "$0")"

IN=$1; REF=$2; OUT=$3
VOICE_PY=${VOICE_PY:-omnivoice_env/bin/python}
VOICE_CKPT=${VOICE_CKPT:?set VOICE_CKPT to the Part 2 checkpoint dir (v1/checkpoint-600)}
ADAPTER=${ADAPTER:-lora_out}
mkdir -p "$OUT"
if [ -d "$IN" ]; then CSVS=$(find "$IN" -name '*.csv' | sort); else CSVS="$IN"; fi

# 1. released CSVs -> JSONL
python prepare_inputs.py --inputs $CSVS --out "$OUT/inputs.jsonl"

# 2. text frontends: ours (model + verifier, rules v3 fallback) and the baseline (sarvam-m + Appendix C)
python infer_frontend.py --adapter "$ADAPTER" --inputs "$OUT/inputs.jsonl" --out "$OUT/system_rewrites.jsonl"
python rewrite.py --inputs "$OUT/inputs.jsonl" --out "$OUT/baseline_rewrites.jsonl"

# 3. pooled speaker: transcript and language from audio alone
python ref_speaker.py --ref_wav "$REF" --out "$OUT/ref.json"

# 4. the same voice reads both rewrites unchanged
for S in system baseline; do
    "$VOICE_PY" synthesize.py --rewrites "$OUT/${S}_rewrites.jsonl" --ref_json "$OUT/ref.json" \
        --out_dir "$OUT/part3/$S" --tts omnivoice --voice_ckpt "$VOICE_CKPT"
done

# 5. check: one WAV per reply for each system
python - "$OUT" <<'PY'
import json, os, sys
out = sys.argv[1]
ids = [json.loads(l)["id"] for l in open(os.path.join(out, "inputs.jsonl"), encoding="utf-8")]
for s in ("system", "baseline"):
    missing = [i for i in ids if not os.path.exists(os.path.join(out, "part3", s, i + ".wav"))]
    print(s, len(ids) - len(missing), "of", len(ids), "WAVs", "MISSING: " + ", ".join(missing) if missing else "")
    assert not missing
PY
echo "done: $OUT/part3/{system,baseline}/<id>.wav (id = team_id__item_id)"
