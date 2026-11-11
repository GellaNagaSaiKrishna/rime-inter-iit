"""Build the phase-2 dev manifest: our 3 recorded speakers (60 items, with real references) plus a harder public set
from FLEURS test (Conneau et al., 2022; CC-BY-4.0; real read speech, native speakers).

FLEURS part:
- 12 enrollment speakers: 4 per enrollment language (hi, ta, en), 2 female and 2 male by the FLEURS gender label.
  Each enrollment is one real FLEURS utterance of 8-25 s, a short-enrollment hard case.
- Targets: 10 sentences that exist in all three languages (FLEURS is parallel), 6-20 words, no digits. Each speaker is
  cloned into those 10 sentences in each of the other two languages: 12 x 2 x 10 = 240 items, 80 per target language.
- The enrollment utterances are never one of the target sentences.
- No same-speaker reference exists in the target language, so this part has no ceiling; it is for ranking systems.

usage: python build_dev.py --fleurs <dir> --own-wav <dir> --own-transcripts <csv> --out manifest.csv"""
import argparse
import csv
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--fleurs", required=True)
ap.add_argument("--own-wav", required=True)
ap.add_argument("--own-transcripts", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
F = Path(a.fleurs)
L2F = {"hi": "hi_in", "ta": "ta_in", "en": "en_us"}
LANGS = ("hi", "ta", "en")


def read(l):
    rows = []
    for r in csv.reader(open(F / L2F[l] / "test.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        p = F / L2F[l] / "test" / r[1]
        if p.exists():
            rows.append({"sid": r[0], "path": str(p), "text": r[2].strip(), "dur": int(r[5]) / 16000,
                         "gender": "female" if r[6].strip().upper().startswith("F") else "male"})
    return rows


data = {l: read(l) for l in LANGS}
text = {l: {} for l in LANGS}
for l in LANGS:
    for r in data[l]:
        text[l].setdefault(r["sid"], r["text"])


def ok(t):
    return 6 <= len(t.split()) <= 20 and not re.search(r"\d", t)


common = sorted(set(text["hi"]) & set(text["ta"]) & set(text["en"]), key=int)
targets = [s for s in common if all(ok(text[l][s]) for l in LANGS)][:10]
assert len(targets) == 10, len(targets)

items = []
for l in LANGS:
    used = set()
    picks = []
    for gender in ("female", "female", "male", "male"):
        cands = [r for r in data[l] if r["gender"] == gender and 8 <= r["dur"] <= 25 and r["sid"] not in targets
                 and r["sid"] not in used]
        r = max(cands, key=lambda r: r["dur"])
        used.add(r["sid"])
        picks.append(r)
    for i, r in enumerate(picks):
        spk = f"F{l}{i + 1}"
        for tl in LANGS:
            if tl == l:
                continue
            for s in targets:
                items.append({"item_id": f"{spk}_{tl}_{s}", "set": "fleurs", "speaker": spk, "gender": r["gender"],
                              "enroll_path": r["path"], "enroll_lang": l, "enroll_dur": round(r["dur"], 2),
                              "target_lang": tl, "text": text[tl][s], "ref_path": ""})

own = list(csv.DictReader(open(a.own_transcripts, encoding="utf-8")))
enr = {r["speaker"]: r for r in own if r["kind"] == "enroll"}
for r in own:
    if r["kind"] != "reference":
        continue
    e = enr[r["speaker"]]
    items.append({"item_id": Path(r["file"]).stem, "set": "own", "speaker": r["speaker"], "gender": "male",
                  "enroll_path": str(Path(a.own_wav) / e["file"]), "enroll_lang": e["language"], "enroll_dur": "",
                  "target_lang": r["language"], "text": r["text"], "ref_path": str(Path(a.own_wav) / r["file"])})

with open(a.out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(items[0]))
    w.writeheader()
    w.writerows(items)
print(f"{len(items)} items -> {a.out}; target sentence ids: {targets}")
