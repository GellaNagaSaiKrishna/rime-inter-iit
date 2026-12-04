#!/usr/bin/env bash
# Part 1 end-term outputs with the frozen commands (see RUN_ENDTERM.md).
set -euo pipefail
R=/mnt/HDD/rime/vedant-repos/frozen
OUT=/mnt/HDD/rime/p1run
export HF_HOME=/mnt/HDD/rime/hf TMPDIR=/mnt/HDD/rime/tmp
SEED=$(cat /home/rime/vedant/outputs/SEED.txt)
# 1. Appendix A sample: 200 pairs from each frozen manifest, with audio
/mnt/HDD/rime/venvs/rime-inter-iit/bin/python $R/Part1/scripts/pipeline.py sample --seed $SEED --out $OUT/pairs
echo PAIRS_DONE
# 2. voice test: 30 sentences in 1960/t03's voice, our system (v1) and the voice-gain baseline
read SENT SPKDIR SPK < $OUT/convert.out
PY=/mnt/HDD/rime/venvs/p2-omnivoice/bin/python
cd "$R/Part-2/midterm phase-2"
$PY build_dev.py --voice-test $SENT $SPKDIR $SPK --out $OUT/voice.csv
$PY synth2.py --backend omnivoice --checkpoint /mnt/HDD/rime/p1p2/exp/v1/checkpoint-600 --manifest $OUT/voice.csv --out $OUT/voice
$PY synth2.py --backend omnivoice --checkpoint /mnt/HDD/rime/p1p2/exp/baseline/checkpoint-600 --manifest $OUT/voice.csv --out $OUT/voice
echo PART1_DONE
