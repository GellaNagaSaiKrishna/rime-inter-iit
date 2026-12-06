"""Official CER split into items whose released text has a digit or symbol and plain items (same rule as
Part-2/checks_endterm.py). Reads the per-item CSVs of the two score_endterm.py runs in this folder.

usage: python digit_split.py <this folder>
"""
import sys
import unicodedata

import pandas as pd


def has_digit_or_symbol(text):
    return any(unicodedata.category(c) == "Nd" or unicodedata.category(c).startswith("S") or c == "%" for c in text)


W = sys.argv[1]
a = pd.read_csv(f"{W}/scores_vs_v1/per_item.csv")      # system = v1 + frontend, baseline = locked v1
b = pd.read_csv(f"{W}/scores_vs_stock/per_item.csv")   # system = v1 + frontend, baseline = stock OmniVoice
dig = a[a.condition == "system"].set_index("pooled_id").text.map(has_digit_or_symbol)
runs = {"v1 + frontend": a[a.condition == "system"], "v1 (locked)": a[a.condition == "baseline"],
        "stock": b[b.condition == "baseline"], "reference": a[a.condition == "reference"]}
rows = []
for name, d in runs.items():
    d = d.set_index("pooled_id").join(dig.rename("dig"))
    for lang in ("all", "hi", "ta", "en"):
        g = d if lang == "all" else d[d.target_language == lang]
        rows.append({"system": name, "language": lang,
                     "cer_digit": round(g[g.dig].cer.mean(), 3) if g.dig.any() else None, "n_digit": int(g.dig.sum()),
                     "cer_plain": round(g[~g.dig].cer.mean(), 3), "n_plain": int((~g.dig).sum())})
out = pd.DataFrame(rows)
out.to_csv(f"{W}/digit_split.csv", index=False)
print(out.to_string(index=False))
