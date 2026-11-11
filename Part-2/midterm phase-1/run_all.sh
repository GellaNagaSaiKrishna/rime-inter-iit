#!/bin/bash
# Part 2 mid-term pipeline: raw phone recordings -> test set -> baseline/ablations/current -> scores -> results rows.
# usage: bash run_all.sh <raw dir with A/ B/ C/ m4a folders> <work dir>
# Needs ffmpeg and a Python env with maya3 (pip install "maya3 @ git+https://github.com/MayaResearch/maya2-native"),
# editdistance and transformers 5.6.2; tested on one RTX 5090 (torch 2.8.0+cu128).
set -euo pipefail
RAW=$1
WORK=$2
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python}
mkdir -p "$WORK/wav" "$WORK/wav_orig"

# 1. m4a (48 kHz AAC, phone recorder) -> mono 48 kHz 16-bit WAV. Fix the one misnamed file (B_h1_07 -> B_hi_07).
for f in "$RAW"/*/*.m4a; do
  b=$(basename "$f" .m4a); b=${b%.wav}; b=${b/B_h1_07/B_hi_07}
  ffmpeg -nostdin -v error -y -i "$f" -ac 1 -ar 48000 -sample_fmt s16 "$WORK/wav/$b.wav"
done
# 2. Speaker A's enrollment is 34 s, over the 30 s limit: keep 0.75-24.83 s, which ends at a sentence boundary
#    (pause found with ffmpeg silencedetect at -35 dB), with 50/120 ms fades.
mv "$WORK/wav/A_enroll_hi.wav" "$WORK/wav_orig/A_enroll_hi.wav"
ffmpeg -nostdin -v error -y -i "$WORK/wav_orig/A_enroll_hi.wav" -ss 0.75 -to 24.83 \
  -af "afade=t=in:d=0.05,afade=t=out:st=23.95:d=0.12" -c:a pcm_s16le "$WORK/wav/A_enroll_hi.wav"

# 3. Test set. data/transcripts.csv holds Whisper drafts (transcribe.py) corrected by hand.
$PY "$HERE/package_testset.py" --wav-dir "$WORK/wav" --transcripts "$HERE/data/transcripts.csv" --out "$WORK/test_set/part2"

# 4. Synthesis: baseline, icl, spk, pool (4 candidates). 5. Rerank -> current. 6. Official measures.
$PY "$HERE/synth.py" --wav-dir "$WORK/wav" --transcripts "$HERE/data/transcripts.csv" --out "$WORK/gen"
$PY "$HERE/rerank.py" --gen "$WORK/gen" --transcripts "$HERE/data/transcripts.csv"
$PY "$HERE/evaluate.py" --wav-dir "$WORK/wav" --gen "$WORK/gen" --transcripts "$HERE/data/transcripts.csv" --out "$HERE/results"
$PY "$HERE/make_results.py" --summary "$HERE/results/summary.csv" --out "$HERE/results/results_part2.csv"
