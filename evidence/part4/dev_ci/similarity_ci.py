"""Part 4 dev: 95% CI for 'similarity real>clone' (report Table 8), ours (ECAPA) against the baseline (WavLM-SV).

Rebuilds the frozen shared-reference pairs (Part4/speaker_similarity/pairwise.py, seed 42) on MANGO, scores them with
the frozen scorers, checks the point values against results/pairwise_mango.csv, then bootstraps over (REF, TTS) pairs
with the Appendix A procedure (1,000 replicates, positions 24 and 974, development seed 0, key
part4_dev/similarity_real_over_clone/<lang>); both scorers use the same draws. Frozen files are imported, not changed.

usage (from frozen Part4/speaker_similarity): python <this> <out_dir>
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path.cwd().parent))
sys.path.insert(0, str(Path.cwd()))
from pairwise import shared_reference_trials  # noqa: E402
from scorers import SCORERS  # noqa: E402
from trials import mango_corpus  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
SEED = "0"


def draws(key, n):
    return np.array([[int(hashlib.sha256(f"{SEED}|bootstrap|{key}|{r}|{j}".encode()).hexdigest(), 16) % n
                      for j in range(n)] for r in range(1, 1001)])


ref_table = pd.read_csv("results/pairwise_mango.csv")
rows, summary = [], []
for lang in ("hindi", "tamil"):
    t = shared_reference_trials(mango_corpus(lang), 42)
    per = {}
    for model in ("ecapa", "wavlm_sv"):
        s = np.asarray(SCORERS[model]().score(t["clip"], t["ref"]))
        tt = t.assign(score=s)
        wins = []
        for tid, g in tt.groupby("text_id"):
            real = g[g.system == "REF"]["score"]
            if real.empty:
                continue
            for sysn, sc in zip(g[g.system != "REF"]["system"], g[g.system != "REF"]["score"]):
                wins.append((f"{tid}~{sysn}", float(real.iloc[0] > sc)))
        per[model] = dict(wins)
        point = np.mean([w for _, w in wins])
        expect = ref_table[(ref_table.model == model) & (ref_table.variant == "raw") & (ref_table.lang == lang)].real_over_clone.iloc[0]
        print(f"{lang} {model}: real>clone {point:.3f} (table {expect:.3f}), {len(wins)} pairs")
        rows += [{"lang": lang, "model": model, "pair": k, "real_higher": v} for k, v in wins]
    keys = sorted(per["ecapa"], key=lambda x: x.encode())
    dr = draws(f"part4_dev/similarity_real_over_clone/{lang}", len(keys))
    for model in ("ecapa", "wavlm_sv"):
        v = np.array([per[model][k] for k in keys])
        reps = np.sort([v[r].mean() for r in dr])
        summary.append({"lang": lang, "model": model, "value": round(v.mean(), 3), "ci_lo": round(reps[24], 3),
                        "ci_hi": round(reps[974], 3), "n_pairs": len(keys)})
pd.DataFrame(rows).to_csv(out / "similarity_pairs.csv", index=False)
pd.DataFrame(summary).to_csv(out / "similarity_ci.csv", index=False)
print(pd.DataFrame(summary).to_string(index=False))
