"""Convert the released Part 3 input CSVs into the JSONL rows every script here reads.

python prepare_inputs.py --inputs released/*.csv --out eval/inputs.jsonl

Each CSV row needs an ID column (reply_id, item_id or id), a text column (text), and a pair column (pair: hi-en / ta-en).
If pair is missing it is taken from the file name (hi_en / ta_en). Pooled IDs (team_id/item_id) are kept in "orig_id";
"id" replaces "/" with "__" so it can be a file name.
"""
import argparse, csv, json, os


def pair_of(row, path):
    p = (row.get("pair") or "").strip().lower().replace("_", "-")
    if p in ("hi-en", "ta-en"):
        return p
    name = os.path.basename(path).lower()
    for p in ("hi-en", "ta-en"):
        if p in name or p.replace("-", "_") in name:
            return p
    raise ValueError(f"no pair for row {row} in {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, seen = [], set()
    for path in a.inputs:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                oid = next((r[k].strip() for k in ("reply_id", "item_id", "id") if r.get(k)), None)
                text = (r.get("text") or "").strip()
                assert oid and text, f"missing id or text in {path}: {r}"
                rid = oid.replace("/", "__")
                assert rid not in seen, f"duplicate id {oid}"
                seen.add(rid)
                rows.append({"id": rid, "orig_id": oid, "pair": pair_of(r, path), "text": text})
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {a.out}: {len(rows)} replies", {p: sum(r['pair'] == p for r in rows) for p in ('hi-en', 'ta-en')})


if __name__ == "__main__":
    main()
