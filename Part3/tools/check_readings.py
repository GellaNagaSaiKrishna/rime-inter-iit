import csv, re, sys
from collections import Counter
R = list(csv.DictReader(open("answers/readings.csv", encoding="utf-8")))
T = {}
for f in ["inputs/hi_en.csv", "inputs/ta_en.csv"]:
    T.update({r["reply_id"]: r["text"] for r in csv.DictReader(open(f, encoding="utf-8"))})
err = []
assert list(R[0].keys()) == ["reply_id","item_id","pair","type","span","accepted_readings","notes"], R[0].keys()
for k, n in Counter(r["item_id"] for r in R).items():
    if n > 1: err.append(f"duplicate item_id {k}")
for r in R:
    rid, span, acc = r["reply_id"], r["span"], r["accepted_readings"]
    if rid not in T: err.append(f"{r['item_id']}: unknown reply_id"); continue
    if span not in T[rid]: err.append(f"{r['item_id']}: span {span!r} not in reply text")
    parts = [p.strip() for p in acc.split("|")]
    if not acc.strip() or any(not p for p in parts): err.append(f"{r['item_id']}: empty reading")
    if any(re.search(r"[0-9₹%]", p) for p in parts): err.append(f"{r['item_id']}: digit/symbol left in a reading")
    if rid.startswith("hi") and re.search("[\u0B80-\u0BFF]", acc): err.append(f"{r['item_id']}: Tamil script in a Hindi row")
    if rid.startswith("ta") and re.search("[\u0900-\u097F]", acc): err.append(f"{r['item_id']}: Devanagari in a Tamil row")
    if r["type"] not in {"amount","date","time","id"}: err.append(f"{r['item_id']}: bad type {r['type']}")
missing = sorted(set(T) - {r["reply_id"] for r in R})
print(f"{len(R)} rows checked")
print("\n".join(err) or "no format errors")
print("replies with no readings (OK only if their only fact is a name):", missing or "none")