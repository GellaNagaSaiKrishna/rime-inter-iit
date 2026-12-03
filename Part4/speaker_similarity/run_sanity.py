"""Tier-2 sanity check: does each scorer order trial types as expected?

  python run_sanity.py --model wavlm_sv --corpus mango
"""
import argparse
import sys
from itertools import combinations
from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve

sys.path.insert(0, str(Path(__file__).parents[1]))  # Part4/, to reuse the MANGO downloader

from scorers import SCORERS
from trials import TRIAL_TYPES, indicvoices_corpus, make_trials, mango_corpus

CORPORA = {"mango": mango_corpus, "indicvoices": indicvoices_corpus}
RESULTS = Path(__file__).parent / "results"


def eer(pos, neg):
    """Equal error rate between same-speaker (pos) and different-speaker (neg) scores."""
    y = [1] * len(pos) + [0] * len(neg)
    fpr, tpr, _ = roc_curve(y, list(pos) + list(neg))
    i = abs(fpr - (1 - tpr)).argmin()
    return (fpr[i] + 1 - tpr[i]) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="wavlm_sv", choices=list(SCORERS))
    ap.add_argument("--corpus", default="mango", choices=list(CORPORA))
    ap.add_argument("--langs", nargs="+", default=["hindi", "tamil"])
    ap.add_argument("--pairwise", action="store_true",
                    help="shared-reference real-vs-clone check on MANGO, raw and cohort-normalised")
    ap.add_argument("--pairwise-models", nargs="+", default=list(SCORERS), choices=list(SCORERS))
    args = ap.parse_args()
    if args.pairwise:
        from pairwise import run
        rows = []
        for model in args.pairwise_models:
            scorer = SCORERS[model]()
            for lang in args.langs:
                for variant, m in run(scorer, mango_corpus(lang), key=f"dev/part4_speaker_real_over_clone/{lang}").items():
                    rows.append({"model": model, "variant": variant, "lang": lang, **m})
        res = pd.DataFrame(rows).round(3)
        print(res.to_string(index=False))
        RESULTS.mkdir(exist_ok=True)
        # Keep rows of models not run this time
        if (RESULTS / "pairwise_mango.csv").exists():
            prev = pd.read_csv(RESULTS / "pairwise_mango.csv")
            res = pd.concat([prev[~prev["model"].isin(res["model"])], res])
        res.to_csv(RESULTS / "pairwise_mango.csv", index=False)
        return

    scorer, rows = SCORERS[args.model](), []
    for lang in args.langs:
        t = make_trials(CORPORA[args.corpus](lang))
        t["score"] = scorer.score(t["clip"], t["ref"])
        RESULTS.mkdir(exist_ok=True)
        t.to_csv(RESULTS / f"trials_{args.model}_{args.corpus}_{lang}.csv", index=False)

        by = {k: g["score"] for k, g in t.groupby("type")}
        row = {"model": args.model, "corpus": args.corpus, "lang": lang}
        row.update({f"mean_{k}": by[k].mean() for k in TRIAL_TYPES if k in by})
        # AUC for each ordered pair of types: P(score of higher type > score of lower type)
        for hi, lo in combinations([k for k in TRIAL_TYPES if k in by], 2):
            row[f"auc_{hi}>{lo}"] = roc_auc_score([1] * len(by[hi]) + [0] * len(by[lo]), list(by[hi]) + list(by[lo]))
        diff = pd.concat([by[k] for k in ("diff_same_gender", "diff_gender") if k in by])
        row["eer_real"] = eer(by["same_real"], diff)
        if "cloned" in by:
            row["eer_cloned"] = eer(by["cloned"], diff)
        rows.append(row)
        if "cloned" in by:
            print(f"\n{lang}: mean score per cloned system\n", t[t.type == "cloned"].groupby("system")["score"].mean().round(3))

    res = pd.DataFrame(rows).round(3)
    print("\n", res.T.to_string(header=False))
    res.to_csv(RESULTS / f"sanity_{args.model}_{args.corpus}.csv", index=False)


if __name__ == "__main__":
    main()
