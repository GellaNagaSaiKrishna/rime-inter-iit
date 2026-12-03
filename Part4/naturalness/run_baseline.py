"""Run a pretrained naturalness scorer on MANGO and report agreement with human ratings.

  python run_baseline.py --mode  python run_baseline.py --model utmosv2
l utmos --langs hindi --variants MUSHRA MUSHRA_DG --limit 50
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1]))  # Part4/, for common.bootstrap
from data import SYSTEMS, clip_level, get_split, load_mango
from metrics import (clip_spearman, pairwise_acc, system_spearman, two_listener_pairwise_acc,
                     two_listener_pairwise_ci, two_listener_spearman, two_listener_spearman_ci)
from ridge import ridge_preds
from scorers import SCORERS
from volume import compare_with_original

# Methods that train on MANGO's train split instead of scoring clips one by one
TRAINED = {"ssl_ridge": ridge_preds}

RESULTS = Path(__file__).parent / "results"
# Each run gets its own folder33 here; the slow model scores stay cached in RESULTS
RUNS = RESULTS / "runs"
# "tts" drops the human REF and MUSHRA anchor ANC: closest to the competition test sets
SUBSETS = {"all_systems": SYSTEMS, "tts": ["FS2", "VITS", "ST2"]}


def cache_path(model_name, lang, normalize_db=None):
    """Each model + language pair gets its own file, and normalized scores never mix with original ones."""
    # A scorer can set cache_tag to keep scores from different settings in separate files
    settings = getattr(SCORERS[model_name], "cache_tag", "")
    suffix = "" if normalize_db is None else f"_norm{normalize_db:g}dB"
    return RESULTS / f"preds_{model_name}{settings}{suffix}_{lang}.csv"


def predict_cached(model_name, lang, paths, limit=None, normalize_db=None):
    """Score each unique clip once; cache to CSV because the models are slow."""
    cache_file = cache_path(model_name, lang, normalize_db)

    # Load the scores saved by earlier runs, if there are any
    if cache_file.exists():
        cached_preds = pd.read_csv(cache_file)
        already_scored = set(cached_preds["clip_path"])
    else:
        cached_preds = None
        already_scored = set()

    # Keep only clips with no saved score. set() also removes repeated clips,
    # and sorting keeps the order the same between runs.
    clips_to_score = sorted(set(paths) - already_scored)

    # --limit caps how many NEW clips are scored in this run (smoke test)
    if limit is not None:
        clips_to_score = clips_to_score[:limit]

    # Everything is already cached, so skip loading the slow model
    if not clips_to_score:
        return cached_preds

    scorer = SCORERS[model_name]() if normalize_db is None else SCORERS[model_name](normalize_db=normalize_db)
    scores = scorer.score(clips_to_score)
    new_preds = pd.DataFrame({"clip_path": clips_to_score, "pred": scores})

    # Add the new scores to the saved ones
    if cached_preds is None:
        all_preds = new_preds
    else:
        all_preds = pd.concat([cached_preds, new_preds])

    # Saved only after all clips finish, so a crash loses this run's scores
    RESULTS.mkdir(exist_ok=True)
    all_preds.to_csv(cache_file, index=False)

    # Includes every cached clip, not just `paths`; callers merge on clip_path
    return all_preds

 
def git_info():
    """Current commit, and whether this folder's Python code has uncommitted changes."""
    here = Path(__file__).parent
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=here,
                                capture_output=True, text=True, check=True).stdout.strip()
        changes = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "*.py"], cwd=here,
                                 capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        # Still allow the run outside a git checkout or without git installed
        return {"git_commit": None, "code_modified": None}
    return {"git_commit": commit, "code_modified": bool(changes)}


def start_run(args):
    """Create this run's folder and save its settings. Returns the folder path."""
    started = datetime.now()
    RUNS.mkdir(parents=True, exist_ok=True)

    # New id = highest existing run id + 1, starting from 1
    existing_ids = []
    for folder in RUNS.glob("run_*"):
        id_text = folder.name.removeprefix("run_")
        if id_text.isdecimal():
            existing_ids.append(int(id_text))
    run_id = max(existing_ids, default=0) + 1

    # If another run started at the same moment and took this id, use the next one
    while True:
        run_dir = RUNS / f"run_{run_id}"
        try:
            run_dir.mkdir()
            break
        except FileExistsError:
            run_id += 1

    # Saved before scoring, so a run that crashes has a config but no metrics.csv
    config = {"run_id": run_id, **vars(args), "subsets": SUBSETS, "command": " ".join(sys.argv),
              "started_at": started.isoformat(timespec="seconds"), **git_info()}
    
    (run_dir / "run_config.json").write_text(json.dumps(config, indent=2) + "\n")
    return run_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="utmosv2", choices=list(SCORERS) + list(TRAINED),
                    help="ssl_ridge is our method: wav2vec2 features + UTMOS, fitted on the train split")
    ap.add_argument("--langs", nargs="+", default=["hindi", "tamil"])
    ap.add_argument("--variants", nargs="+", default=["MUSHRA"],
                    help="MANGO protocol: MUSHRA, MUSHRA_DG, MUSHRA_NMR, MUSHRA_DG_NMR")
    ap.add_argument("--splits", nargs="+", default=["dev", "test", "all"])
    ap.add_argument("--limit", type=int, help="score at most N new clips (smoke test)")
    ap.add_argument("--normalize-db", type=float,
                    help="utmos only: normalize speech loudness to this dB (sv56 is usually run at -26) "
                         "and compare against the saved scores on the original audio")
    ap.add_argument("--save-head", action="store_true",
                    help="ssl_ridge only: save the fitted head to checkpoints/ for evaluate.py")
    ap.add_argument("--noise-aug", action="store_true",
                    help="ssl_ridge only: also train on noisy copies of the train clips (augment.py)")
    ap.add_argument("--noisy-eval", action="store_true",
                    help="ssl_ridge or utmos: also report every split on a noisy copy of each clip "
                         "(same listener ratings), as <split>_noisy rows")
    ap.add_argument("--ci", action="store_true",
                    help="add 95%% bootstrap CIs (Appendix A, seed 0) of the two-listener agreement and pairwise "
                         "ranking, for the all_systems rows; same draws for every model")
    args = ap.parse_args()
    if args.save_head and args.model != "ssl_ridge":
        ap.error("--save-head is only for --model ssl_ridge")
    if args.noise_aug and args.model != "ssl_ridge":
        ap.error("--noise-aug is only for --model ssl_ridge")
    if args.noisy_eval and args.model not in ("ssl_ridge", "utmos"):
        ap.error("--noisy-eval is only for --model ssl_ridge or utmos")
    if args.normalize_db is not None and args.model != "utmos":
        ap.error("--normalize-db is only implemented for --model utmos")
    run_dir = start_run(args)

    # One entry per lang + variant + split + subset combination; becomes the results table
    rows = []
    # Original-vs-normalized comparison tables, filled only when --normalize-db is used
    volume_tables = []
    for lang in args.langs:
        for variant in args.variants:
            # Every individual rating, one row per (rater, clip)
            ratings = load_mango(lang, variant)

            # Average the raters' scores to get one human score per clip (the target)
            clips = clip_level(ratings)

            # Train/dev/test label for each sentence, so a sentence stays in one split
            split = get_split(clips["text_id"], lang)

            # Noisy copy 1 of every clip, scored against the clean clip's ratings (--noisy-eval)
            noisy = None
            if args.noisy_eval:
                from augment import noisy_copies
                noisy = noisy_copies(clips)
                noisy = noisy[noisy["copy"] == 1].drop(columns="copy")

            # Model scores; the cache is per language, so variants sharing audio reuse them
            if args.model in TRAINED:
                # Fitted on this variant's train-split ratings, then scores every clip
                preds = TRAINED[args.model](clips, split, lang, save_head=args.save_head,
                                            noise_aug=args.noise_aug, extra=noisy)
            else:
                preds = predict_cached(args.model, lang, clips["clip_path"], args.limit, args.normalize_db)
                if noisy is not None:
                    from augment import TAG
                    from ridge import utmos_scores
                    preds = pd.concat([preds, pd.DataFrame({"clip_path": noisy["clip_path"],
                                                            "pred": utmos_scores(noisy["clip_path"], lang, TAG)})])

            # One table with human score, split and model score for each clip.
            # merge keeps only matching rows, so clips skipped by --limit drop out here.
            df = clips.merge(split, on="text_id").merge(preds, on="clip_path")
            evals = [("", df, ratings)]
            if noisy is not None:
                to_noisy = dict(zip(clips["clip_path"], noisy["clip_path"]))
                evals.append(("_noisy", noisy.merge(split, on="text_id").merge(preds, on="clip_path"),
                              ratings.assign(clip_path=ratings["clip_path"].map(to_noisy))))

            for (suffix, df_e, ratings_e), name in [(e, n) for e in evals for n in args.splits]:
                # "all" means every clip, including the train split
                d = df_e if name == "all" else df_e[df_e["split"] == name]

                # Evaluate each group of systems separately (see SUBSETS)
                for subset, systems in SUBSETS.items():
                    s = d[d["system"].isin(systems)]

                    # spearman: per-clip agreement with human scores
                    # pairwise_acc: how often the model orders two systems' versions
                    #               of the same sentence the way humans did
                    # pairwise_two_listener: the same, counting only what two raters agree on
                    # spearman_two_listener: agreement computed the official way, on pairs of raters
                    # spearman_ceiling: how well those pairs of raters agree with each other
                    # system_spearman: whether the model ranks whole systems like humans
                    agreement, ceiling = two_listener_spearman(s, ratings_e)
                    rows.append({"model": args.model + ("+noise_aug" if args.noise_aug else ""),
                                 "normalize_db": args.normalize_db,
                                 "lang": lang, "variant": variant, "split": name + suffix, "subset": subset, "n_clips": len(s), "spearman": clip_spearman(s),
                                 "spearman_two_listener": agreement, "spearman_ceiling": ceiling,
                                 "pairwise_acc": pairwise_acc(s),
                                 "pairwise_two_listener": two_listener_pairwise_acc(s, ratings_e),
                                 "system_spearman": system_spearman(s)})
                    if args.ci and subset == "all_systems":
                        key = f"dev/part4_naturalness/{lang}/{variant}/{name}{suffix}"
                        _, _, (lo, hi) = two_listener_spearman_ci(s, ratings_e, key + "/agreement")
                        _, (plo, phi) = two_listener_pairwise_ci(s, ratings_e, key + "/pairwise")
                        rows[-1].update(agreement_ci_lo=lo, agreement_ci_hi=hi, pairwise_ci_lo=plo, pairwise_ci_hi=phi)
            # Per-system means: sanity check that REF > TTS > ANC for both humans and model
            print(f"\n{lang}/{variant} per-system means:\n", df.groupby("system")[["human", "pred"]].mean().round(2))

            # Does normalizing change the results? Compares against the original-audio cache.
            if args.normalize_db is not None:
                table = compare_with_original(df, cache_path(args.model, lang), SUBSETS)
                if table is not None:
                    volume_tables.append(table.assign(lang=lang, variant=variant))

    if volume_tables:
        volume_result = pd.concat(volume_tables, ignore_index=True).round(3)
        print("\nNormalized vs original audio:\n", volume_result.to_string(index=False))
        volume_result.to_csv(run_dir / "volume_comparison.csv", index=False)

    # Print the final table of all metrics
    res = pd.DataFrame(rows).round(3)
    print("\n", res.to_string(index=False))

    # Stored inside this run's folder, so earlier runs are never replaced
    res.to_csv(run_dir / "metrics.csv", index=False)
    print(f"\nSaved run to {run_dir}")


if __name__ == "__main__":
    main()
