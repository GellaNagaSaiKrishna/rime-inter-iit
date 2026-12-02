"""Convert answers/readings.csv + inputs/*.csv into the baseline scorer's dev-set format,
so the human recordings can be checked with transcribe.py + score.py.

python readings_to_devset.py <Part3 dir> <out dir>
-> <out>/test_hi_en.jsonl, <out>/test_ta_en.jsonl
"""
import csv, json, os, re, sys

part3, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
texts = {}
for f in ["hi_en.csv", "ta_en.csv"]:
    for r in csv.DictReader(open(os.path.join(part3, "inputs", f), encoding="utf-8")):
        texts[r["reply_id"]] = r["text"]

facts = {}
for r in csv.DictReader(open(os.path.join(part3, "answers", "readings.csv"), encoding="utf-8")):
    if r["type"] == "id":
        span = r["span"]
        ident = re.sub(r"[\s\-/#]", "", span)
        # word parts = lowercase words (3+ letters) in the listed readings that also occur inside the ID
        words = sorted({w for p in r["accepted_readings"].split("|") for w in p.split()
                        if w.isalpha() and w.islower() and len(w) >= 3 and w in span.lower()
                        and w not in ("dot", "the", "rate")}, key=len, reverse=True)
        f = {"type": "id", "span": span, "id": ident, "word_parts": words}
    else:
        f = {"type": r["type"], "span": r["span"], "accepted": [p.strip() for p in r["accepted_readings"].split("|")]}
    facts.setdefault(r["reply_id"], []).append(f)

for pre in ["hi", "ta"]:
    with open(os.path.join(out, f"test_{pre}_en.jsonl"), "w", encoding="utf-8") as fo:
        for rid in sorted(t for t in texts if t.startswith(pre)):
            fo.write(json.dumps({"id": rid, "pair": pre + "-en", "text": texts[rid],
                                 "facts": facts.get(rid, []), "names": [], "traps": []}, ensure_ascii=False) + "\n")
print("wrote", out)
