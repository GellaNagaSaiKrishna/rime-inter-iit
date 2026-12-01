"""Part 3 automatic proxy for the 'mixed-language reading' measure (the 2 points scored by listeners).

Listeners judge whether a reply is read in the right language(s) (not translated, mixed words kept in their own
language), by the same person, and naturally. We automate the first part: LANGUAGE RETENTION.

  For each dev reply, take the reply's non-fact words (everything except the amount/date/time/ID/number spans and
  the names, which facts_names already scores; digits dropped). A word is *kept* if it is found in the system output,
  in its own script or in another script (lenient cross-script match, same rule as score.py). The reply scores
  kept / words; a Tamil reply rewritten into Hindi, or words dropped or replaced, lowers it.
  mixed_language_reading = mean over replies.  Also reported: translated_rate = share of replies scoring < 0.5.

  Same-person (speaker similarity) and naturalness are NOT scored here: they need the voice and listeners.

python mixed_lang.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/rules_rewrites.jsonl \
                     --field rewrite --tag rules_text --out outputs
"""
import argparse, csv, json, os, statistics as st
from matching import tokenize, tok_eq


def own_words(d):
    toks = tokenize(d["text"])
    drop = [tokenize(f["span"]) for f in d["facts"]] + [tokenize(n["span"]) for n in d["names"]]
    for span in drop:                                  # remove each span's tokens once
        for t in span:
            if t in toks: toks.remove(t)
    return [t for t in toks if not any(c.isdigit() for c in t) and len(t) > 1]


def retention(d, out_text, lenient):
    words, out = own_words(d), tokenize(out_text)
    if not words: return None
    kept = sum(any(tok_eq(o, w, lenient) for o in out) for w in words)
    return kept / len(words)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", nargs="+", required=True)
    ap.add_argument("--hyp", required=True)
    ap.add_argument("--field", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    hyp = {}
    for l in open(a.hyp, encoding="utf-8"):
        if l.strip():
            r = json.loads(l); hyp[r["id"]] = r.get(a.field) or ""
    rows, per = [], {}
    for p in a.dev:
        for l in open(p, encoding="utf-8"):
            if not l.strip(): continue
            d = json.loads(l)
            v = retention(d, hyp.get(d["id"], ""), True)
            if v is not None: per.setdefault(d["pair"], []).append(v)
    allv = []
    for pair, vs in per.items():
        allv += vs
        rows.append({"system": a.tag, "pair": pair, "n_replies": len(vs), "mixed_language_reading": round(st.mean(vs), 4),
                     "translated_rate": round(sum(v < 0.5 for v in vs) / len(vs), 4)})
    rows.append({"system": a.tag, "pair": "all", "n_replies": len(allv), "mixed_language_reading": round(st.mean(allv), 4),
                 "translated_rate": round(sum(v < 0.5 for v in allv) / len(allv), 4)})
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"{a.tag}_mixedlang.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)


if __name__ == "__main__":
    main()
