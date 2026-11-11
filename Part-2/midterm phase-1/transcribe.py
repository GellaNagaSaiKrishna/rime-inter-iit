"""Draft transcripts of our recordings with Whisper-large-v3.
The drafts are only a starting point: a native speaker corrects them by ear before they go into
test_set/part2/inputs/sentences.csv. The enrollment transcript is needed by Maya3 ICL prompting.

usage: python Part-2/cloning/transcribe.py --wav-dir <dir of <spk>_<lang>_<nn>.wav> --out Part-2/cloning/data/drafts.csv"""
import argparse
import csv
import re
from pathlib import Path

from p2common import ENROLL_LANG, Whisper

ap = argparse.ArgumentParser()
ap.add_argument("--wav-dir", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

rows = []
for p in sorted(Path(a.wav_dir).glob("*.wav")):
    m = re.fullmatch(r"([ABC])_(enroll_(hi|ta|en)|(hi|ta|en)_(\d\d))", p.stem)
    if not m:
        raise SystemExit(f"unexpected file name {p.name}")
    spk = m[1]
    lang = m[3] or m[4]
    rows.append({"file": p.name, "speaker": spk, "kind": "enroll" if m[3] else "reference",
                 "language": lang, "path": str(p)})
    if m[3]:
        assert lang == ENROLL_LANG[spk], p.name

asr = Whisper()
for lang in ("hi", "ta", "en"):
    sub = [r for r in rows if r["language"] == lang]
    for r, t in zip(sub, asr([r["path"] for r in sub], lang)):
        r["text"] = t

Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["file", "speaker", "kind", "language", "text"], extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {a.out}")
