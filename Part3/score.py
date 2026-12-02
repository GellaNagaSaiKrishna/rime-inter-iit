"""Automatic dev-set proxies for the Part 3 measures.

  facts_names  ~ "Facts and names": share of a reply's facts (amount/date/time/number/ID) and names found
                 in the system's text, averaged over replies. Reported strict and lenient.
  trap_acc     ~ part of "Right language": Latin-script Hindi look-alikes (the=थे, to=तो) rendered in Devanagari.
  wrong_script share of replies written mostly in the OTHER pair's script (Tamil reply rewritten into
               Devanagari = translated into Hindi). Text mode only; ASR forces the script.
  residual     share of replies whose text still contains digits / ₹ / % / @ (unreadable for TTS).

Text mode   (--field rewrite): scores the LLM rewrite itself -> upper bound before TTS.
Audio mode  (--field asr):     scores an ASR transcript of the synthesized audio (see score_audio.py).

python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_rewrites.jsonl \
                --field rewrite --tag baseline_text --out outputs/
"""
import argparse, csv, json, os, statistics as st
from matching import tokenize, match_any_reading, match_id, residual_symbols


def wrong_script(pair, text):
    deva = sum(0x0900 <= ord(c) <= 0x097F for c in text)
    taml = sum(0x0B80 <= ord(c) <= 0x0BFF for c in text)
    return (deva > taml) if pair == "ta-en" else (taml > deva)


def score_reply(dev, hyp_text, lenient):
    toks = tokenize(hyp_text)
    items = []
    for f in dev["facts"]:
        ok = (match_id(toks, f["id"], f.get("word_parts", []), lenient) if f["type"] == "id"
              else match_any_reading(toks, f["accepted"], lenient))
        items.append((f["type"], f["span"], ok))
    for n in dev["names"]:
        items.append(("name", n["span"], match_any_reading(toks, n["forms"], lenient)))
    traps = [(t["span"], match_any_reading(toks, t["forms"], False)) for t in dev.get("traps", [])]
    return items, traps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", nargs="+", required=True)
    ap.add_argument("--hyp", required=True, help="jsonl with id + text field")
    ap.add_argument("--field", default="rewrite")
    ap.add_argument("--tag", default="baseline")
    ap.add_argument("--out", default="outputs")
    a = ap.parse_args()

    dev = {}
    for p in a.dev:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                r = json.loads(l); dev[r["id"]] = r
    hyp = {}
    for l in open(a.hyp, encoding="utf-8"):
        if l.strip():
            r = json.loads(l); hyp[r["id"]] = r

    os.makedirs(a.out, exist_ok=True)
    detail = open(os.path.join(a.out, f"{a.tag}_detail.csv"), "w", newline="", encoding="utf-8")
    w = csv.writer(detail)
    w.writerow(["id", "pair", "kind", "span", "strict_ok", "lenient_ok"])
    per = {}  # pair -> lists
    missing = [i for i in dev if i not in hyp]
    for rid, d in dev.items():
        text = hyp.get(rid, {}).get(a.field, "")          # missing output scores 0
        s_items, traps = score_reply(d, text, False)
        l_items, _ = score_reply(d, text, True)
        for (k, sp, s_ok), (_, _, l_ok) in zip(s_items, l_items):
            w.writerow([rid, d["pair"], k, sp, int(s_ok), int(l_ok)])
        for sp, ok in traps:
            w.writerow([rid, d["pair"], "trap", sp, int(ok), int(ok)])
        P = per.setdefault(d["pair"], {"strict": [], "lenient": [], "trap": [], "resid": [], "wrong": [], "by_kind": {}})
        P["strict"].append(sum(x[2] for x in s_items) / len(s_items))
        P["lenient"].append(sum(x[2] for x in l_items) / len(l_items))
        P["trap"] += [ok for _, ok in traps]
        P["resid"].append(residual_symbols(text) > 0)
        P["wrong"].append(wrong_script(d["pair"], text))
        for k, _, ok in l_items:
            P["by_kind"].setdefault(k, []).append(ok)
    detail.close()

    rows = []
    for pair, P in sorted(per.items()):
        rows.append({
            "system": a.tag, "pair": pair, "n_replies": len(P["strict"]),
            "facts_names_strict": round(st.mean(P["strict"]), 4),
            "facts_names_lenient": round(st.mean(P["lenient"]), 4),
            "trap_acc": round(st.mean(P["trap"]), 4) if P["trap"] else "",
            "residual_symbol_rate": round(st.mean(P["resid"]), 4),
            "wrong_script_rate": round(st.mean(P["wrong"]), 4),
            **{f"lenient_{k}": round(st.mean(v), 4) for k, v in sorted(P["by_kind"].items())},
        })
    allS = [x for P in per.values() for x in P["strict"]]
    allL = [x for P in per.values() for x in P["lenient"]]
    rows.append({"system": a.tag, "pair": "all", "n_replies": len(allS),
                 "facts_names_strict": round(st.mean(allS), 4), "facts_names_lenient": round(st.mean(allL), 4)})
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(os.path.join(a.out, f"{a.tag}_summary.csv"), "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=keys); cw.writeheader(); cw.writerows(rows)
    for r in rows: print(r)
    if missing: print(f"WARNING: {len(missing)} dev items had no output and scored 0: {missing[:5]}")


if __name__ == "__main__":
    main()
