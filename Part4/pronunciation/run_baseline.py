"""Run an ASR-proxy pronunciation scorer on the controlled-mispronunciation dev set.

  python run_baseline.py --model whisper_cer
  python run_baseline.py --model mms_cer --langs tamil --limit 20

Label = number of injected errors (REF real recordings and clean TTS have 0). A good score falls
as errors rise. Reported:
  spearman      Spearman(score, -n_errors) over all clips (REF + TTS)
  pairwise_acc  pairs of the same sentence and system with different n_errors; a tie is wrong
  detect_<c>    share of 1-error clips scored strictly below the clean clip of the same sentence
                and system, per contrast c (how often a single error of that type is noticed)
"""
import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from data import load_manifest
from scorers import SCORERS, ASRCERScorer

RESULTS = Path(__file__).parent / "results"


def transcribe_cached(model_name, lang, manifest, limit=None):
    """Transcribe each clip once; cache to CSV because the ASR models are slow."""
    cache = RESULTS / f"transcripts_{model_name}_{lang}.csv"
    done = pd.read_csv(cache, keep_default_na=False) if cache.exists() else None
    seen = set(done["clip_id"]) if done is not None else set()
    todo = manifest[~manifest["clip_id"].isin(seen)].head(limit)
    if len(todo):
        scorer = SCORERS[model_name]()
        new = pd.DataFrame({"clip_id": todo["clip_id"], "transcript": scorer.transcribe(todo["audio_path"], lang)})
        done = new if done is None else pd.concat([done, new])
        RESULTS.mkdir(exist_ok=True)
        done.to_csv(cache, index=False)
    return done


def pairwise_acc(df):
    """Same sentence and system, different number of errors: the one with fewer errors must score higher."""
    correct = total = 0
    for _, g in df.groupby(["text_id", "system"]):
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            if a["n_errors"] == b["n_errors"]:
                continue
            total += 1
            correct += np.sign(a["pred"] - b["pred"]) == np.sign(b["n_errors"] - a["n_errors"])
    return correct / total if total else np.nan


def detection_by_contrast(df):
    """For each 1-error clip: is it scored strictly below the clean clip of the same sentence and system?"""
    clean = df[df["n_errors"] == 0].set_index(["text_id", "system"])["pred"]
    one = df[(df["n_errors"] == 1) & (df["system"] != "REF")].copy()
    one["contrast"] = one["edits"].map(lambda e: json.loads(e)[0]["contrast"])
    one["detected"] = [p < clean.get((t, s), np.nan) for p, t, s in zip(one["pred"], one["text_id"], one["system"])]
    return one.groupby("contrast")["detected"].mean()


def run_pair_dev(args):
    """Minimal-pair dev set: build it if needed, then score the baseline, the MMS transcribe-and-match
    ablation and our CTC method on the same items."""
    from pair_dev import CTCPair, ComboPair, IndicPair, MMSMatch, WhisperMatch, build, evaluate, summarise
    root = args.pair_dev
    if not (root / "items.csv").exists():
        n_clips, n_items = build(args.pair_source, args.pair_script, root)
        print(f"built pair dev set: {n_clips} clips, {n_items} items")
    out = RESULTS / "pair_dev"
    out.mkdir(parents=True, exist_ok=True)
    METHODS = {"whisper_match": WhisperMatch, "mms_match": MMSMatch, "ctc_mms": CTCPair,
               "ctc_indic": IndicPair, "ctc_mms_indic": ComboPair}
    tables = []
    for name, method in [(n, METHODS[n]) for n in args.pair_methods]:
        if args.pair_summary_only:  # re-summarise the saved items, no model is run
            from pair_dev import wide_from_items
            items = pd.read_csv(out / f"items_{name}.csv")
            wide = wide_from_items(items)
        else:
            items, wide = evaluate(root, method())
        summary, by_cat, by_sys = summarise(items, wide, name)
        items.to_csv(out / f"items_{name}.csv", index=False)
        by_cat.to_csv(out / f"by_category_{name}.csv", index=False)
        by_sys.to_csv(out / f"by_system_{name}.csv", index=False)
        print(f"\n{name}\n", summary.round(3).to_string(index=False), "\n", by_cat.round(3).to_string(index=False),
              "\n", by_sys.round(3).to_string(index=False))
        tables.append(summary)
    # Rows of methods not run this time are kept, so the summary always holds every method run so far
    new = pd.concat(tables).round(3)
    if (out / "summary.csv").exists():
        old = pd.read_csv(out / "summary.csv")
        new = pd.concat([old[~old["method"].isin(new["method"])], new])
    new.to_csv(out / "summary.csv", index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="whisper_cer", choices=list(SCORERS))
    ap.add_argument("--langs", nargs="+", default=["hindi", "tamil"])
    ap.add_argument("--splits", nargs="+", default=["dev", "test", "all"])
    ap.add_argument("--limit", type=int, help="transcribe at most N new clips (smoke test)")
    ap.add_argument("--pair-dev", type=Path,
                    help="minimal-pair dev folder: run word identification and error detection there instead")
    ap.add_argument("--pair-source", type=Path, help="built Part 4 set to copy the dev pairs' clips from")
    ap.add_argument("--pair-script", type=Path, help="recording script CSV (Filename, Sentence to Record)")
    ap.add_argument("--pair-summary-only", action="store_true",
                    help="rebuild summary.csv (with CIs) from the saved items_<method>.csv, without running models")
    ap.add_argument("--pair-methods", nargs="+", default=["whisper_match", "mms_match", "ctc_mms"],
                    choices=["whisper_match", "mms_match", "ctc_mms", "ctc_indic", "ctc_mms_indic"])
    args = ap.parse_args()
    if args.pair_dev:
        return run_pair_dev(args)

    rows = []
    for lang in args.langs:
        m = load_manifest(lang)
        tr = transcribe_cached(args.model, lang, m, args.limit)
        df = m.merge(tr, on="clip_id")
        df["pred"] = ASRCERScorer.score(df["transcript"], df["text"])
        df.drop(columns=["edits"]).to_csv(RESULTS / f"preds_{args.model}_{lang}.csv", index=False)
        for name in args.splits:
            d = df if name == "all" else df[df["split"] == name]
            row = {"model": args.model, "lang": lang, "split": name, "n_clips": len(d),
                   "spearman": spearmanr(d["pred"], -d["n_errors"]).statistic,
                   "spearman_tts": spearmanr(d.loc[d.system != "REF", "pred"], -d.loc[d.system != "REF", "n_errors"]).statistic,
                   "pairwise_acc": pairwise_acc(d[d["system"] != "REF"])}
            row.update({f"detect_{c}": v for c, v in detection_by_contrast(d).items()})
            rows.append(row)
        # Sanity check: score should fall with errors, and real speech should sit near clean TTS
        print(f"\n{lang} mean score by system x n_errors:\n",
              df.pivot_table(index="system", columns="n_errors", values="pred", aggfunc="mean").round(2))

    res = pd.DataFrame(rows).round(3)
    print("\n", res.T.to_string(header=False))
    res.to_csv(RESULTS / f"{args.model}.csv", index=False)


if __name__ == "__main__":
    main()
