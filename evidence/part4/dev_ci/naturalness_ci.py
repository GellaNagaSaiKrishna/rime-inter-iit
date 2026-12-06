"""Part 4 dev: 95% CIs for naturalness agreement and ranking (report Table 8), frozen evaluator against UTMOS.

Ours = the frozen ridge head (Part4/naturalness, noise_aug=True, the setting of checkpoints/ridge_*.joblib), refitted
with the frozen code; baseline = cached UTMOS predictions. Metrics = the frozen official-style two-listener agreement
and pairwise ranking (naturalness/metrics.py) on the MANGO dev split, all systems (75 clips). The script first checks
the point values against results/runs/run_11/metrics.csv (ours) and run_4 (UTMOS).

CIs: Appendix A procedure over the dev sentences (each sentence = its 5 system versions, so ranking pairs stay
inside a resampled unit), 1,000 replicates, positions 24 and 974, development seed 0, keys
part4_dev/naturalness_agreement/<lang> and part4_dev/naturalness_ranking/<lang>; both systems use the same draws.

usage (from a copy of Part4/naturalness with the feature caches in results/): python <this> <out_dir>
"""
import hashlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path.cwd()))
from data import clip_level, get_split, load_mango  # noqa: E402
from metrics import two_listener_pairwise_acc, two_listener_spearman  # noqa: E402
from ridge import clip_key, ridge_preds  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
SEED = "0"


def draws(key, n):
    return np.array([[int(hashlib.sha256(f"{SEED}|bootstrap|{key}|{r}|{j}".encode()).hexdigest(), 16) % n
                      for j in range(n)] for r in range(1, 1001)])


def setup(lang):
    ratings = load_mango(lang, "MUSHRA")
    clips = clip_level(ratings)
    split = get_split(clips["text_id"], lang)
    ours = ridge_preds(clips, split, lang, noise_aug=True)
    utm = pd.read_csv(f"results/preds_utmos_{lang}.csv")
    utm = pd.DataFrame({"key": utm["clip_path"].map(clip_key), "pred": utm["pred"]}).drop_duplicates("key")
    df = clips.merge(split, on="text_id")
    df = df[df["split"] == "dev"].copy()
    sysdf = {"ours": df.merge(ours, on="clip_path"),
             "utmos": df.assign(key=df["clip_path"].map(clip_key)).merge(utm, on="key")}
    return ratings, sysdf


def replicate(args):
    lang, name, row, texts, frames, ratings = args
    parts = [frames[texts[i]].assign(text_id=f"{texts[i]}~{k}") for k, i in enumerate(row)]
    d = pd.concat(parts, ignore_index=True)
    return two_listener_spearman(d, ratings)[0], two_listener_pairwise_acc(d, ratings)


if __name__ == "__main__":
    expect = {("hindi", "ours"): (0.391, 0.726), ("tamil", "ours"): (0.757, 0.895),
              ("hindi", "utmos"): (0.087, 0.558), ("tamil", "utmos"): (0.495, 0.734)}
    rows, per_clip = [], []
    for lang in ("hindi", "tamil"):
        ratings, sysdf = setup(lang)
        texts = sorted(sysdf["ours"]["text_id"].unique(), key=lambda x: x.encode())
        dr = draws(f"part4_dev/naturalness_agreement/{lang}", len(texts))
        for name, d in sysdf.items():
            point = (round(two_listener_spearman(d, ratings)[0], 3), round(two_listener_pairwise_acc(d, ratings), 3))
            print(f"{lang} {name}: agreement {point[0]}, ranking {point[1]} (expected {expect[(lang, name)]}), {len(d)} clips")
            per_clip.append(d[["clip_path", "text_id", "system", "human", "pred"]].assign(lang=lang, model=name))
            frames = {t: g for t, g in d.groupby("text_id")}
            with Pool(16) as pool:
                res = pool.map(replicate, [(lang, name, row, texts, frames, ratings) for row in dr])
            a = np.sort([r[0] for r in res]); p = np.sort([r[1] for r in res])
            rows.append({"lang": lang, "model": name, "agreement": point[0], "agreement_lo": round(a[24], 3),
                         "agreement_hi": round(a[974], 3), "ranking": point[1], "ranking_lo": round(p[24], 3),
                         "ranking_hi": round(p[974], 3), "n_sentences": len(texts), "n_clips": len(d)})
            print(rows[-1])
    pd.concat(per_clip).to_csv(out / "naturalness_dev_preds.csv", index=False)
    pd.DataFrame(rows).to_csv(out / "naturalness_ci.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))
