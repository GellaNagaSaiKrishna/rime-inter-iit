#!/usr/bin/env bash
set -euo pipefail
export HF_HOME=/mnt/HDD/rime/hf TMPDIR=/mnt/HDD/rime/tmp
PY=/mnt/HDD/rime/venvs/p2-omnivoice/bin/python; OUT=/mnt/HDD/rime/p2run
cd "/mnt/HDD/rime/vedant-repos/frozen/Part-2/midterm phase-2"
$PY build_dev.py --test-sets $(cat $OUT/teams.txt) --out $OUT/eval_manifest.csv
$PY synth2.py --backend omnivoice --checkpoint /mnt/HDD/rime/p1p2/exp/v1/checkpoint-600 --manifest $OUT/eval_manifest.csv --out $OUT/gen   # our system
$PY synth2.py --backend omnivoice --manifest $OUT/eval_manifest.csv --out $OUT/gen                                                      # baseline: stock OmniVoice
echo PART2_DONE
