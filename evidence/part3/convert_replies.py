"""Released part3/replies.csv -> the column names the frozen Part3/prepare_inputs.py reads.
Only renames: pooled_id -> id, language_pair -> pair; text is copied unchanged. No row is added, dropped or reordered.
usage: python convert_replies.py <released replies.csv> <out csv>"""
import csv, sys
src, dst = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src, encoding="utf-8-sig", newline="")))
out = [{"id": r["pooled_id"], "pair": r["language_pair"], "text": r["text"]} for r in rows]
ids = [r["id"] for r in out]
assert len(out) == 50 and len(set(ids)) == 50, "expected 50 unique pooled IDs"
assert {p: sum(r["pair"] == p for r in out) for p in ("hi-en", "ta-en")} == {"hi-en": 25, "ta-en": 25}
with open(dst, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, ["id", "pair", "text"]); w.writeheader(); w.writerows(out)
back = list(csv.DictReader(open(dst, encoding="utf-8", newline="")))
assert [r["text"] for r in back] == [r["text"] for r in rows], "texts changed"
print(f"wrote {dst}: 50 replies, texts identical to {src}")
