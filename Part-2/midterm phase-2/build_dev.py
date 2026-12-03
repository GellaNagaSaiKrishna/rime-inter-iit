"""Build the phase-2 dev manifest: our 3 recorded speakers (60 items, with real references) plus a harder public set
from FLEURS test (Conneau et al., 2022; CC-BY-4.0; real read speech, native speakers).

FLEURS part:
- 12 enrollment speakers: 4 per enrollment language (hi, ta, en), 2 female and 2 male by the FLEURS gender label.
  Each enrollment is one real FLEURS utterance of 8-25 s, a short-enrollment hard case.
- Targets: 10 sentences that exist in all three languages (FLEURS is parallel), 6-20 words, no digits. Each speaker is
  cloned into those 10 sentences in each of the other two languages: 12 x 2 x 10 = 240 items, 80 per target language.
- The enrollment utterances are never one of the target sentences.
- No same-speaker reference exists in the target language, so this part has no ceiling; it is for ranking systems.

--test-sets: instead, build the evaluation manifest from released Part 2 test sets (the organizers' pooled inputs).
Each folder is one team's set: inputs/enrollment.csv (speaker_id, enrollment_file, enrollment_language) and
inputs/sentences.csv (sentence_id, speaker_id, language, text). Item id = <folder name>/<sentence_id>. Nothing in
answers/ is read.

usage: python build_dev.py --fleurs <dir> --own-wav <dir> --own-transcripts <csv> --out manifest.csv
       python build_dev.py --test-sets <released>/part2/<team> [...] --out eval_manifest.csv"""
import argparse
import csv
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--fleurs")
ap.add_argument("--own-wav")
ap.add_argument("--own-transcripts")
ap.add_argument("--test-sets", nargs="+", help="released Part 2 test-set folders (inputs/ only is read)")
ap.add_argument("--voice-test", nargs=3, metavar=("SENTENCES_CSV", "SPEAKER_SET_DIR", "SPEAKER_ID"),
                help="Part 1 voice test: the released Maithili sentences (sentence_id,text), read in the voice of one "
                     "pooled Part 2 speaker (its test-set folder and speaker_id); target language mai")
ap.add_argument("--out", required=True)
a = ap.parse_args()

if a.voice_test:
    sent_csv, d, spk = a.voice_test
    d = Path(d)
    e = {r["speaker_id"]: r for r in csv.DictReader(open(d / "inputs" / "enrollment.csv", encoding="utf-8"))}[spk]
    items = [{"item_id": f"voice/{r['sentence_id']}", "set": "eval", "speaker": f"{d.name}/{spk}", "gender": "",
              "enroll_path": str((d / "inputs" / e["enrollment_file"]).resolve()), "enroll_lang": e["enrollment_language"],
              "enroll_dur": e.get("duration_s", ""), "target_lang": "mai", "text": r["text"], "ref_path": ""}
             for r in csv.DictReader(open(sent_csv, encoding="utf-8"))]
    items.sort(key=lambda x: x["item_id"].encode())
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(items[0]))
        w.writeheader()
        w.writerows(items)
    print(f"{len(items)} Maithili voice-test items in {d.name}/{spk}'s voice -> {a.out}")
    sys.exit(0)

if a.test_sets:
    items = []
    for d in map(Path, a.test_sets):
        enr = {r["speaker_id"]: r for r in csv.DictReader(open(d / "inputs" / "enrollment.csv", encoding="utf-8"))}
        for r in csv.DictReader(open(d / "inputs" / "sentences.csv", encoding="utf-8")):
            e = enr[r["speaker_id"]]
            items.append({"item_id": f"{d.name}/{r['sentence_id']}", "set": "eval", "speaker": f"{d.name}/{r['speaker_id']}",
                          "gender": "", "enroll_path": str((d / "inputs" / e["enrollment_file"]).resolve()),
                          "enroll_lang": e["enrollment_language"], "enroll_dur": e.get("duration_s", ""),
                          "target_lang": r["language"], "text": r["text"], "ref_path": ""})
    items.sort(key=lambda x: x["item_id"].encode())
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(items[0]))
        w.writeheader()
        w.writerows(items)
    print(f"{len(items)} evaluation items from {len(a.test_sets)} test sets -> {a.out}")
    sys.exit(0)
if not (a.fleurs and a.own_wav and a.own_transcripts):
    ap.error("--fleurs, --own-wav and --own-transcripts are needed unless --test-sets is given")
F = Path(a.fleurs)
L2F = {"hi": "hi_in", "ta": "ta_in", "en": "en_us"}  # our language code -> FLEURS folder name
LANGS = ("hi", "ta", "en")


def read(l):
    """All FLEURS test utterances of language l whose audio exists: sentence id, path, text, duration, gender."""
    rows = []
    for r in csv.reader(open(F / L2F[l] / "test.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        p = F / L2F[l] / "test" / r[1]
        if p.exists():
            rows.append({"sid": r[0], "path": str(p), "text": r[2].strip(), "dur": int(r[5]) / 16000,
                         "gender": "female" if r[6].strip().upper().startswith("F") else "male"})
    return rows


data = {l: read(l) for l in LANGS}
# text[lang][sentence_id] = sentence. FLEURS is parallel: the same id is the same sentence in every language.
text = {l: {} for l in LANGS}
for l in LANGS:
    for r in data[l]:
        text[l].setdefault(r["sid"], r["text"])


def ok(t):
    """A usable target sentence: 6-20 words and no digits (digits would make the CER depend on how numbers are read)."""
    return 6 <= len(t.split()) <= 20 and not re.search(r"\d", t)


# ---- the 10 target sentences: ids present in all three languages and usable in all three
common = sorted(set(text["hi"]) & set(text["ta"]) & set(text["en"]), key=int)
targets = [s for s in common if all(ok(text[l][s]) for l in LANGS)][:10]
assert len(targets) == 10, len(targets)

# ---- FLEURS items: 4 speakers per enrollment language, each cloned into the 10 targets in the other two languages
items = []
for l in LANGS:  # l = the language the speaker enrolls in
    used = set()
    picks = []
    # 2 female + 2 male speakers; for each, the longest 8-25 s clip that is not a target sentence
    for gender in ("female", "female", "male", "male"):
        cands = [r for r in data[l] if r["gender"] == gender and 8 <= r["dur"] <= 25 and r["sid"] not in targets
                 and r["sid"] not in used]
        r = max(cands, key=lambda r: r["dur"])
        used.add(r["sid"])
        picks.append(r)
    for i, r in enumerate(picks):
        spk = f"F{l}{i + 1}"  # speaker name, e.g. Fhi1 = first Hindi-enrolled FLEURS speaker
        for tl in LANGS:  # tl = target language; skip the enrollment language (the task is cross-lingual)
            if tl == l:
                continue
            for s in targets:
                # one item: speak sentence s in language tl in this speaker's voice; no real reference exists
                # (ref_path empty), so FLEURS can rank systems but has no ceiling
                items.append({"item_id": f"{spk}_{tl}_{s}", "set": "fleurs", "speaker": spk, "gender": r["gender"],
                              "enroll_path": r["path"], "enroll_lang": l, "enroll_dur": round(r["dur"], 2),
                              "target_lang": tl, "text": text[tl][s], "ref_path": ""})

# ---- our own 3 speakers: each recorded one enrollment clip plus 10 reference sentences in each other language
own = list(csv.DictReader(open(a.own_transcripts, encoding="utf-8")))
enr = {r["speaker"]: r for r in own if r["kind"] == "enroll"}  # speaker -> their enrollment clip
for r in own:
    if r["kind"] != "reference":
        continue
    # one item per real reference recording: the system must say the same sentence, and the real recording
    # (ref_path) gives the ceiling for similarity and CER
    e = enr[r["speaker"]]
    items.append({"item_id": Path(r["file"]).stem, "set": "own", "speaker": r["speaker"], "gender": "male",
                  "enroll_path": str(Path(a.own_wav) / e["file"]), "enroll_lang": e["language"], "enroll_dur": "",
                  "target_lang": r["language"], "text": r["text"], "ref_path": str(Path(a.own_wav) / r["file"])})

# 240 FLEURS + 60 own = 300 rows; every synthesis and scoring script reads this file
with open(a.out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(items[0]))
    w.writeheader()
    w.writerows(items)
print(f"{len(items)} items -> {a.out}; target sentence ids: {targets}")
