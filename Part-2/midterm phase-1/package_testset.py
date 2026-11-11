"""Build test_set/part2/ in the mid-term layout (guidelines 1.3 and 2.1).
  inputs/enrollment/<spk>_enroll_<lang>.wav   enrollment clips (10-30 s, one language each)
  inputs/enrollment.csv                       speaker_id, enrollment_file, enrollment_language, duration_s
  inputs/sentences.csv                        sentence_id, speaker_id, language, text
  answers/<sentence_id>.wav                   the speaker's real recording of each sentence
  answers/references.csv                      sentence_id, speaker_id, language, audio_path
Checks the recording specification: mono WAV, >= 16 kHz, >= 16-bit, enrollment 10-30 s, sentences 5-20 words.

usage: python Part-2/cloning/package_testset.py --wav-dir <wav> --transcripts Part-2/cloning/data/transcripts.csv --out <dir>/part2"""
import argparse
import csv
import shutil
from pathlib import Path

import soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("--wav-dir", required=True)
ap.add_argument("--transcripts", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
out = Path(a.out)
(out / "inputs" / "enrollment").mkdir(parents=True, exist_ok=True)
(out / "answers").mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader(open(a.transcripts, encoding="utf-8")))


def check(p):
    i = sf.info(str(p))
    assert i.format == "WAV" and i.channels == 1 and i.samplerate >= 16000 and i.subtype in ("PCM_16", "PCM_24", "PCM_32"), (p, i)
    return i.duration


enr, sents, refs = [], [], []
for r in rows:
    src = Path(a.wav_dir) / r["file"]
    d = check(src)
    if r["kind"] == "enroll":
        assert 10 <= d <= 30, (src, d)
        shutil.copy(src, out / "inputs" / "enrollment" / r["file"])
        enr.append({"speaker_id": r["speaker"], "enrollment_file": f"enrollment/{r['file']}",
                    "enrollment_language": r["language"], "duration_s": round(d, 2)})
    else:
        n = len(r["text"].split())
        assert 5 <= n <= 20, (r["file"], n)
        sid = Path(r["file"]).stem
        shutil.copy(src, out / "answers" / r["file"])
        sents.append({"sentence_id": sid, "speaker_id": r["speaker"], "language": r["language"], "text": r["text"]})
        refs.append({"sentence_id": sid, "speaker_id": r["speaker"], "language": r["language"], "audio_path": r["file"]})


def dump(p, rs):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rs[0]))
        w.writeheader()
        w.writerows(rs)


dump(out / "inputs" / "enrollment.csv", enr)
dump(out / "inputs" / "sentences.csv", sents)
dump(out / "answers" / "references.csv", refs)
print(f"{len(enr)} speakers, {len(sents)} sentences -> {out}")
