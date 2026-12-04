#!/usr/bin/env bash
# Steps 2 (baseline), 4 (baseline voice) and 5 (check) of the frozen Part3/run_final.sh, same commands.
set -euo pipefail
until grep -q '^DONE' /mnt/HDD/rime/p3run/sarvam_download.log; do sleep 30; done
SNAP=$(grep '^DONE' /mnt/HDD/rime/p3run/sarvam_download.log | awk '{print $2}')
cd "$SNAP"
grep 'sarvamai/sarvam-m@' /mnt/HDD/rime/vedant-repos/frozen/freeze.txt | awk '{print $1"  "$3}' | sha256sum -c -
echo SHARDS_OK
cd /mnt/HDD/rime/vedant-repos/frozen/Part3
export PATH=/mnt/HDD/rime/venvs/part3/bin:$PATH HF_HOME=/mnt/HDD/rime/hf TMPDIR=/mnt/HDD/rime/tmp HF_HUB_OFFLINE=1
OUT=/mnt/HDD/rime/p3run/eval
python rewrite.py --inputs "$OUT/inputs.jsonl" --out "$OUT/baseline_rewrites.jsonl"
/mnt/HDD/rime/venvs/p2-omnivoice/bin/python synthesize.py --rewrites "$OUT/baseline_rewrites.jsonl" --ref_json "$OUT/ref.json" \
    --out_dir "$OUT/part3/baseline" --tts omnivoice --voice_ckpt /mnt/HDD/rime/p1p2/exp/v1/checkpoint-600
python - "$OUT" <<'PY'
import json, os, sys
out = sys.argv[1]
ids = [json.loads(l)["id"] for l in open(os.path.join(out, "inputs.jsonl"), encoding="utf-8")]
for s in ("system", "baseline"):
    missing = [i for i in ids if not os.path.exists(os.path.join(out, "part3", s, i + ".wav"))]
    print(s, len(ids) - len(missing), "of", len(ids), "WAVs", "MISSING: " + ", ".join(missing) if missing else "")
    assert not missing
PY
echo BASELINE_DONE
