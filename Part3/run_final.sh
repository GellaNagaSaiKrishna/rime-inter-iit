#!/usr/bin/env bash
# Part 3 final evaluation run: our system and the baseline on the released replies, in the pooled speaker's voice.
#
#   bash run_final.sh <released_inputs_dir_or_csvs> <pooled_speaker_enrollment.wav> <out_dir>
#
# Needs: lora_out/ (frozen adapter, SHA-256 in freeze.txt), the main env (requirements.txt), and the voice env
# VOICE_PY (default maya_env/bin/python, see README).
# VOICE is ON HOLD: it must be the frozen Part 2 system, used unchanged for our system and the baseline.
# Until Part 2 freezes it, VOICE is maya (maya2-native) or omnivoice.
set -euo pipefail
cd "$(dirname "$0")"

IN=$1; REF=$2; OUT=$3
VOICE=${VOICE:-maya}
VOICE_PY=${VOICE_PY:-maya_env/bin/python}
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
        --out_dir "$OUT/part3/$S" --tts "$VOICE"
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
