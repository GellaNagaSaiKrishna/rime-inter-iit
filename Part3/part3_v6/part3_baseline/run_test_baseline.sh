#!/usr/bin/env bash
# Test-set baseline: sarvam-m rewrite -> text score -> TTS (Maya and OmniVoice) -> ASR -> audio scores.
# Uses the files under /kaggle/working/rime-inter-iit/Part3 (no Kaggle dataset needed).
# Run from a notebook cell:  !bash /kaggle/working/rime-inter-iit/Part3/part3_v6/part3_baseline/run_test_baseline.sh
#
# Resumable: rerun the same command after a crash or session reset. Every stage skips work already on disk
# (rewrites, wavs and ASR lines are written one reply at a time), and existing venvs are reused.
# Set SKIP_INSTALL=1 to skip the pip/uv installs on a rerun.
set -euo pipefail

BASE=/kaggle/working/rime-inter-iit/Part3/part3_v6/part3_baseline
REF_WAV=/kaggle/working/rime-inter-iit/Part3/Rime_Baseline_with_audio/spk.wav
REF_TEXT="भारत में अनेक स्मारक हैं और हर एक स्मारक का अपना ऐतिहासिक महत्व है, भारतीय संस्कृति को लंबे समय तक जीवित रखने के लिए"
MAYA_ENV=/kaggle/working/maya_env
OMNI_ENV=/kaggle/working/omnivoice_env
INPUTS="test_set/test_hi_en.jsonl test_set/test_ta_en.jsonl"
REWRITES=outputs/test_baseline_rewrites.jsonl

cd "$BASE"
mkdir -p outputs
T="--dev $INPUTS --out outputs"
stamp() { echo; echo "===== $(date '+%F %T')  $*"; }

# --- Dependencies ---
if [ "${SKIP_INSTALL:-0}" != 1 ]; then
  stamp "installing dependencies"
  pip -q install -U "transformers>=4.51,<4.60" accelerate bitsandbytes soundfile sentencepiece \
      indic-transliteration==2.3.82 rapidfuzz onnxruntime uv
  if [ ! -x "$MAYA_ENV/bin/python" ]; then
    uv venv --python 3.12 "$MAYA_ENV"
    uv pip install --python "$MAYA_ENV/bin/python" \
        "maya3[server] @ git+https://github.com/MayaResearch/maya2-native" soundfile numpy \
        --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
  fi
  if [ ! -x "$OMNI_ENV/bin/python" ]; then
    uv venv --python 3.12 "$OMNI_ENV"
    uv pip install --python "$OMNI_ENV/bin/python" \
        torch==2.8.0 torchaudio==2.8.0 "omnivoice[tn]" soundfile numpy \
        --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
  fi
fi

# --- Hugging Face login (uses $HF_TOKEN if set, otherwise the Kaggle secret HF_TOKEN) ---
python - <<'EOF'
import os
from huggingface_hub import login
tok = os.environ.get("HF_TOKEN")
if not tok:
    from kaggle_secrets import UserSecretsClient
    tok = UserSecretsClient().get_secret("HF_TOKEN")
login(tok)
EOF

# --- Stage 1: sarvam-m rewrite (resumable; ~5 min per reply on 2x T4) + text score ---
n_in=$(cat $INPUTS | grep -c .)
n_done=$( [ -f "$REWRITES" ] && grep -c . "$REWRITES" || echo 0 )
if [ "$n_done" -lt "$n_in" ]; then
  stamp "rewrite: $n_done / $n_in done, continuing"
  python rewrite.py --inputs $INPUTS --out "$REWRITES"
else
  stamp "rewrite: all $n_in done, skipping"
fi
python score.py $T --hyp "$REWRITES" --field rewrite --tag test_baseline_text

# --- Stage 2: synthesize with both voices (resumable: existing wavs are skipped) ---
stamp "synthesize: maya"
"$MAYA_ENV/bin/python" synthesize.py --rewrites "$REWRITES" \
    --ref_wav "$REF_WAV" --ref_text "$REF_TEXT" --ref_lang hi \
    --out_dir outputs/test_baseline_maya_wavs --tts maya
stamp "synthesize: omnivoice"
"$OMNI_ENV/bin/python" synthesize.py --rewrites "$REWRITES" \
    --ref_wav "$REF_WAV" --ref_text "$REF_TEXT" --ref_lang hi \
    --out_dir outputs/test_baseline_omnivoice_wavs --tts omnivoice

# --- Stage 3: ASR + audio scores for each voice (resumable: transcribed clips are skipped) ---
for TTS in maya omnivoice; do
  stamp "ASR + score: $TTS"
  python transcribe.py --wav_dir outputs/test_baseline_${TTS}_wavs --out outputs/test_baseline_${TTS}_asr.jsonl
  python score.py $T --hyp outputs/test_baseline_${TTS}_asr.jsonl --field asr --tag test_baseline_${TTS}_audio
  python mixed_lang.py $T --hyp outputs/test_baseline_${TTS}_asr.jsonl --field asr --tag test_baseline_${TTS}_audio
done
stamp "all done"
