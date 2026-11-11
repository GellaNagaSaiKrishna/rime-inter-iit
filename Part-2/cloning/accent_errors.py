"""Count accent-type errors in Whisper transcripts: native contrasts that the target language has and the
enrollment language may lack. The CER average hides them, and they are what listeners judge as non-native.
  hi_aspiration: a reference word with an aspirated stop (kh gh ch jh Th Dh th dh ph bh) is heard with the plain
                 stop instead (ghante -> gante). Tamil has no aspirated stops, so B (Tamil enrollment) is at risk.
  ta_zha:        a reference word with zha (U+0BB4) is heard with la or La instead (mazhai -> malai).
A word counts only when the hypothesis contains the de-contrasted form and not the correct form, so ASR spelling
noise elsewhere in the word does not count.

usage: python Part-2/cloning/accent_errors.py --per-item Part-2/cloning/results/per_item.csv --transcripts Part-2/cloning/data/transcripts.csv"""
import argparse
import csv
from collections import defaultdict

from p2common import normalize

ASP = {"ख": "क", "घ": "ग", "छ": "च", "झ": "ज", "ठ": "ट", "ढ": "ड", "थ": "त", "ध": "द", "फ": "प", "भ": "ब"}
ZHA = {"ழ": ("ல", "ள")}

ap = argparse.ArgumentParser()
ap.add_argument("--per-item", required=True)
ap.add_argument("--transcripts", required=True)
ap.add_argument("--out", default=None)
a = ap.parse_args()
text = {r["file"]: r["text"] for r in csv.DictReader(open(a.transcripts, encoding="utf-8"))}


def variants(word, table):
    """Every form of `word` with exactly one contrastive letter replaced by its merged counterpart."""
    out = set()
    for i, ch in enumerate(word):
        for rep in ((table[ch],) if isinstance(table.get(ch), str) else table.get(ch, ())):
            out.add(word[:i] + rep + word[i + 1:])
    return out


stats = defaultdict(lambda: [0, 0])  # (system, category, speaker) -> [errors, opportunities]
for r in csv.DictReader(open(a.per_item, encoding="utf-8")):
    lang = r["language"]
    if lang not in ("hi", "ta"):
        continue
    cat, table = ("hi_aspiration", ASP) if lang == "hi" else ("ta_zha", ZHA)
    hyp = set(normalize(r["hyp"]).split())
    for w in normalize(text[r["file"]]).split():
        v = variants(w, table)
        if not v:
            continue
        k = (r["system"], cat, r["speaker"])
        stats[k][1] += 1
        stats[k][0] += int(w not in hyp and bool(v & hyp))

rows = []
for (s, c, spk), (e, n) in sorted(stats.items()):
    rows.append({"system": s, "category": c, "speaker": spk, "errors": e, "opportunities": n})
tot = defaultdict(lambda: [0, 0])
for r in rows:
    tot[(r["system"], r["category"])][0] += r["errors"]
    tot[(r["system"], r["category"])][1] += r["opportunities"]
for (s, c), (e, n) in sorted(tot.items()):
    rows.append({"system": s, "category": c, "speaker": "all", "errors": e, "opportunities": n})
    print(f"{s:9s} {c:14s} {e:3d}/{n:3d}")
if a.out:
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["system", "category", "speaker", "errors", "opportunities"])
        w.writeheader()
        w.writerows(rows)
