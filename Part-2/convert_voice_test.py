"""Released Part 1 voice-test inputs -> the layout the frozen build_dev.py --voice-test reads.
Only renames and copies: pooled_id (with "/" as "__") becomes sentence_id, so IDs that repeat across teams stay
distinct; the speaker clip goes into <out>/<team>/inputs/ with an enrollment.csv. Texts and order are unchanged.
usage: python convert_voice_test.py <released>/part1 <out dir>
prints the build_dev.py arguments: <sentences csv> <speaker set dir> <speaker id>"""
import csv, shutil, sys
from pathlib import Path
src, out = Path(sys.argv[1]), Path(sys.argv[2])
spk = next(csv.DictReader(open(src / "speaker.csv", encoding="utf-8-sig")))
team, sid = spk["pooled_speaker_id"].split("/")
inp = out / team / "inputs"
inp.mkdir(parents=True, exist_ok=True)
wav = Path(spk["enrollment_audio"]).name
shutil.copyfile(src / spk["enrollment_audio"], inp / wav)
with open(inp / "enrollment.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f, lineterminator="\n").writerows([["speaker_id", "enrollment_file", "enrollment_language"],
                                                  [sid, wav, spk["enrollment_language"]]])
rows = list(csv.DictReader(open(src / "sentences.csv", encoding="utf-8-sig")))
conv = [{"sentence_id": r["pooled_id"].replace("/", "__"), "text": r["text"]} for r in rows]
assert len(conv) == len({r["sentence_id"] for r in conv}) == 30, "expected 30 unique pooled IDs"
sent = out / "sentences_converted.csv"
with open(sent, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["sentence_id", "text"], lineterminator="\n"); w.writeheader(); w.writerows(conv)
assert [r["text"] for r in csv.DictReader(open(sent, encoding="utf-8"))] == [r["text"] for r in rows], "texts changed"
print(sent, out / team, sid)
