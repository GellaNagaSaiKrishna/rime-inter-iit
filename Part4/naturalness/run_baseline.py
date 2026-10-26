"""Run a pretrained naturalness scorer on MANGO and report agreement with human ratings.

  python run_baseline.py --model utmosv2
  python run_baseline.py --model utmos --langs hindi --variants MUSHRA MUSHRA_DG --limit 50
"""
import argparse
from pathlib import Path

import pandas as pd

from data import SYSTEMS, clip_level, get_split, load_mango
from metrics import clip_spearman, pairwise_acc, system_spearman
from scorers import SCORERS

RESULTS = Path(__file__).parent / "results"
# "tts" drops the human REF and MUSHRA anchor ANC: closest to the competition test sets
SUBSETS = {"all_systems": SYSTEMS, "tts": ["FS2", "VITS", "ST2"]}


def predict_cached(model_name, lang, paths, limit=None):
    """Score each unique clip once; cache to CSV because the models are slow."""
    cache = RESULTS / f"preds_{model_name}_{lang}.csv"
    done = pd.read_csv(cache) if cache.exists() else None
    todo = sorted(set(paths) - (set(done["clip_path"]) if done is not None else set()))[:limit]
    if todo:
        new = pd.DataFrame({"clip_path": todo, "pred": SCORERS[model_name]().score(todo)})
        done = new if done is None else pd.concat([done, new])
        RESULTS.mkdir(exist_ok=True)
        done.to_csv(cache, index=False)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="utmosv2", choices=list(SCORERS))
    ap.add_argument("--langs", nargs="+", default=["hindi", "tamil"])
    ap.add_argument("--variants", nargs="+", default=["MUSHRA"],
                    help="MANGO protocol: MUSHRA, MUSHRA_DG, MUSHRA_NMR, MUSHRA_DG_NMR")
    ap.add_argument("--splits", nargs="+", default=["dev", "test", "all"])
    ap.add_argument("--limit", type=int, help="score at most N new clips (smoke test)")
    args = ap.parse_args()

    rows = []
    for lang in args.langs:
        for variant in args.variants:
            clips = clip_level(load_mango(lang, variant))
            split = get_split(clips["text_id"], lang)
            preds = predict_cached(args.model, lang, clips["clip_path"], args.limit)
            df = clips.merge(split, on="text_id").merge(preds, on="clip_path")
            for name in args.splits:
                d = df if name == "all" else df[df["split"] == name]
                for subset, systems in SUBSETS.items():
                    s = d[d["system"].isin(systems)]
                    rows.append({"model": args.model, "lang": lang, "variant": variant, "split": name,
                                 "subset": subset, "n_clips": len(s), "spearman": clip_spearman(s),
                                 "pairwise_acc": pairwise_acc(s), "system_spearman": system_spearman(s)})
            # Per-system means: sanity check that REF > TTS > ANC for both humans and model
            print(f"\n{lang}/{variant} per-system means:\n", df.groupby("system")[["human", "pred"]].mean().round(2))

    res = pd.DataFrame(rows).round(3)
    print("\n", res.to_string(index=False))
    RESULTS.mkdir(exist_ok=True)
    res.to_csv(RESULTS / f"{args.model}.csv", index=False)


if __name__ == "__main__":
    main()
