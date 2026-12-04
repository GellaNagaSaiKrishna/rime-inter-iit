#!/usr/bin/env bash
# Part 4 with the frozen evaluator, then start the Part 3 baseline (needs the GPU memory Part 4 uses).
set -euo pipefail
cd /mnt/HDD/rime/vedant-repos/frozen
set -a; . /home/rime/vedant/rime-inter-iit/.env; set +a
export HF_HOME=/mnt/HDD/rime/hf TMPDIR=/mnt/HDD/rime/tmp
PY=/mnt/HDD/rime/venvs/rime-inter-iit/bin/python; R=/mnt/HDD/rime/p4run; W=/mnt/HDD/rime/endterm_work
for S in ours baseline; do
  $PY Part4/evaluate.py --manifest $R/clips_converted.csv --audio-root $W --out $R/part4_$S.csv --system $S --seed 0
  echo "PART4_${S}_DONE $(date +%H:%M)"
done
$PY - <<'PY'
import pandas as pd
ids = set(pd.read_csv("/mnt/HDD/rime/p4run/clips_converted.csv", dtype=str)["clip_id"])
for s in ("ours", "baseline"):
    d = pd.read_csv(f"/mnt/HDD/rime/p4run/part4_{s}.csv", dtype=str, keep_default_na=False)
    assert list(d.columns) == ["clip_id", "criterion", "score", "predicted_word"], d.columns
    per = d.groupby("clip_id")["criterion"].apply(set)
    assert set(per.index) == ids and all(v == {"naturalness", "pronunciation", "speaker_similarity"} for v in per)
    assert (d["score"] != "").all() and (d["predicted_word"] != "").all()
    print(s, len(d), "rows,", len(per), "clips, every clip x 3 criteria, no empty score or predicted_word")
PY
echo PART4_DONE
(nohup /mnt/HDD/rime/p3run/retry_baseline.sh > /mnt/HDD/rime/p3run/retry_baseline.log 2>&1 &)
