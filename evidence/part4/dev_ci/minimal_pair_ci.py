"""Part 4 dev: 95% CI for minimal-pair word identification (report Table 8), ours (MMS CTC) against the baseline
(Whisper + match), from the frozen per-item results Part4/pronunciation/results/pair_dev/items_<method>.csv.

Appendix A procedure over clips (each clip gives two items: its own word and its partner's), 1,000 replicates,
positions 24 and 974, development seed 0, key part4_dev/word_identification/<lang>; both methods use the same draws.

usage: python <this> <pair_dev results dir> <out_dir>
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

src, out = Path(sys.argv[1]), Path(sys.argv[2])
SEED = "0"


def draws(key, n):
    return np.array([[int(hashlib.sha256(f"{SEED}|bootstrap|{key}|{r}|{j}".encode()).hexdigest(), 16) % n
                      for j in range(n)] for r in range(1, 1001)])


methods = {"ours": "ctc_mms", "baseline": "whisper_match"}
items = {k: pd.read_csv(src / f"items_{m}.csv") for k, m in methods.items()}
rows = []
for lang in sorted(items["ours"].language.unique()):
    clips = sorted(items["ours"][items["ours"].language == lang].clip_id.astype(str).unique(), key=lambda x: x.encode())
    dr = draws(f"part4_dev/word_identification/{lang}", len(clips))
    for k, d in items.items():
        d = d[d.language == lang]
        per_clip = d.groupby(d.clip_id.astype(str))["word_correct"].agg(["sum", "size"]).reindex(clips)
        s, n = per_clip["sum"].to_numpy(float), per_clip["size"].to_numpy(float)
        reps = np.sort([s[r].sum() / n[r].sum() for r in dr])
        rows.append({"lang": lang, "method": k, "word_identification": round(s.sum() / n.sum(), 3),
                     "ci_lo": round(reps[24], 3), "ci_hi": round(reps[974], 3), "n_items": int(n.sum()), "n_clips": len(clips)})
pd.DataFrame(rows).to_csv(out / "minimal_pair_ci.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
