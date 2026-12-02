"""Part 4 evaluator: the command-line tool in the official input/output contract.

    python Part4/evaluate.py --manifest <set>/inputs/manifest.csv --out scores.csv            # our system
    python Part4/evaluate.py --manifest <set>/inputs/manifest.csv --out base.csv --system baseline
    python Part4/evaluate.py --freeze > part4_freeze.txt     # Part 4 block of freeze.txt (commit, hashes, commands)

Input: clip_id, audio_path, language (Hindi/Tamil), text, reference_audio_path, target_word, contrast.
Output: one row per clip and criterion: clip_id, criterion, score, predicted_word.
predicted_word is filled on every row of a minimal-pair clip (both target_word and contrast given).

                    ours                                     baseline
naturalness         ridge on wav2vec2 layer + UTMOS, trained  UTMOS
                    on MANGO with noise augmentation
pronunciation       MMS-1b-all CTC log-prob of `text`        Whisper-large-v3, 1 + 4 max(0, 1 - CER)
minimal pairs       likelier of the two texts under CTC      Whisper word nearest by edit distance
speaker_similarity  ECAPA-TDNN cosine to the reference       WavLM-SV cosine to the reference

A criterion's score is left empty only when its input is missing (no text, or no reference audio).
"""
import argparse
import gc
import hashlib
import subprocess
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import torch

HERE = Path(__file__).parent
# naturalness/ first: its modules import `scorers` and `data` by bare name
sys.path[:0] = [str(HERE / "naturalness"), str(HERE / "pronunciation"), str(HERE)]

LANGS = {"hindi": "hindi", "hi": "hindi", "tamil": "tamil", "ta": "tamil"}
CRITERIA = ["naturalness", "pronunciation", "speaker_similarity"]


def speaker_scorers():
    """speaker_similarity/scorers.py, loaded by path: its module name clashes with naturalness/scorers.py."""
    spec = importlib.util.spec_from_file_location("speaker_scorers", HERE / "speaker_similarity" / "scorers.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SCORERS


def free(*models):
    del models
    gc.collect()
    torch.cuda.empty_cache()


def blank(x):
    return pd.isna(x) or not str(x).strip()


def load_manifest(path, audio_root):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing_cols = {"clip_id", "audio_path", "language"} - set(df.columns)
    if missing_cols:
        sys.exit(f"manifest is missing columns: {sorted(missing_cols)}")
    for col in ["text", "reference_audio_path", "target_word", "contrast"]:
        if col not in df.columns:
            df[col] = ""

    # audio_path is relative to the set's root in the official layout (inputs/clips/x.wav, manifest in
    # inputs/), but some sets may make it relative to the manifest itself: try both, then the cwd
    roots = [Path(audio_root)] if audio_root else [path.parent.parent, path.parent, Path.cwd()]

    def resolve(p):
        if blank(p):
            return ""
        if Path(p).is_absolute():
            return p
        for root in roots:
            if (root / p).exists():
                return str(root / p)
        return str(roots[0] / p)

    df["audio"] = df["audio_path"].map(resolve)
    df["reference"] = df["reference_audio_path"].map(resolve)
    df["lang"] = df["language"].str.strip().str.lower().map(LANGS)

    bad_lang = df.loc[df["lang"].isna(), "language"].unique()
    if len(bad_lang):
        sys.exit(f"unknown language values: {list(bad_lang)} (expected Hindi or Tamil)")
    absent = [p for p in pd.concat([df["audio"], df["reference"]]).unique() if p and not Path(p).exists()]
    if absent:
        sys.exit(f"{len(absent)} audio files not found, e.g. {absent[:3]}; set --audio-root")
    df["pair"] = [not blank(t) and not blank(c) for t, c in zip(df["target_word"], df["contrast"])]
    return df


def naturalness(df, system):
    from scorers import UTMOSScorer
    from ridge import RidgeNaturalness
    scorer = RidgeNaturalness() if system == "ours" else UTMOSScorer()
    scores = pd.Series(index=df.index, dtype=float)
    for lang, g in df.groupby("lang"):
        scores[g.index] = scorer.score(g["audio"].tolist(), lang) if system == "ours" \
            else scorer.score(g["audio"].tolist())
    free(scorer)
    return scores


def pronunciation(df, system):
    """Pronunciation score for clips with text, and predicted_word for minimal-pair clips."""
    from pair_dev import CTCPair, WhisperMatch
    method = CTCPair() if system == "ours" else WhisperMatch()
    scores = pd.Series(index=df.index, dtype=float)
    words = pd.Series("", index=df.index, dtype=object)
    # Grouped by language so the MMS adapter is switched once per language
    for lang, g in df.groupby("lang"):
        code = {"hindi": "hi", "tamil": "ta"}[lang]  # the key pair_dev's methods expect
        for i, r in g.iterrows():
            if blank(r["text"]):
                continue
            scores[i] = method.pronunciation(r["audio"], r["text"], code)
            if r["pair"]:
                words[i] = method.word(r["audio"], r["text"], r["target_word"], r["contrast"], code)
    free(method)
    return scores, words


def speaker_similarity(df, system):
    scorer = speaker_scorers()["ecapa" if system == "ours" else "wavlm_sv"]()
    has_ref = df["reference"] != ""
    scores = pd.Series(index=df.index, dtype=float)
    scores[has_ref] = scorer.score(df.loc[has_ref, "audio"].tolist(), df.loc[has_ref, "reference"].tolist())
    free(scorer)
    return scores


WEIGHT_SUFFIXES = {".safetensors", ".bin", ".pt", ".pth", ".ckpt", ".joblib"}
SEED = 0  # inference is deterministic; the seed only fixes torch/numpy state in case a library samples


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def checkpoints():
    """(label, file) for every model checkpoint either system loads, from the local caches."""
    from huggingface_hub.constants import HF_HUB_CACHE
    from common.hf import REVISIONS
    from ridge import HEADS, SSL_MODEL, SSL_REVISION
    # Only the models evaluate.py loads (REVISIONS also pins models used in optional experiments)
    used = ["facebook/mms-1b-all", "openai/whisper-large-v3", "microsoft/wavlm-base-plus-sv",
            "speechbrain/spkrec-ecapa-voxceleb"]
    repos = dict({r: REVISIONS[r] for r in used}, **{SSL_MODEL: SSL_REVISION})
    out = [(f"ridge head ({lang})", HEADS / f"ridge_{lang}.joblib") for lang in ("hindi", "tamil")]
    for repo, rev in sorted(repos.items()):
        # the cached snapshot folder: only the files we load (MMS: base model + hin/tam adapters)
        snap = Path(HF_HUB_CACHE) / f"models--{repo.replace('/', '--')}" / "snapshots" / rev
        files = [f for f in sorted(snap.rglob("*")) if f.suffix in WEIGHT_SUFFIXES
                 and not (f.name.startswith("adapter.") and f.name.split(".")[1] not in ("hin", "tam"))]
        if not files:
            sys.exit(f"no cached checkpoint for {repo}@{rev}: run the evaluator once first")
        out += [(f"{repo}@{rev[:12]}", f) for f in files]
    hub = Path(torch.hub.get_dir())  # UTMOS22 strong via tarepan/SpeechMOS:v1.2.0
    out += [("tarepan/SpeechMOS:v1.2.0 utmos22_strong", f) for f in sorted((hub / "checkpoints").glob("utmos22_strong*"))]
    return out


def print_freeze():
    repo = HERE.parent
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no", "--", "Part4"],
                           capture_output=True, text=True).stdout.strip()
    run = "python Part4/evaluate.py --manifest <released inputs>/manifest.csv"
    print("## Part 4: automatic evaluator (Hindi, Tamil)")
    print(f"code commit: {commit}" + ("   WARNING: Part4/ has uncommitted changes" if dirty else ""))
    print(f"system:   {run} --out part4_ours.csv --system ours --seed {SEED}")
    print(f"baseline: {run} --out part4_baseline.csv --system baseline --seed {SEED}")
    print("scoring:  python Part4/score.py --seed <published seed> --set <team_id> <set dir> part4_ours.csv "
          "part4_baseline.csv [--set ...]")
    print(f"seed: {SEED} (inference is deterministic: no sampling)")
    print("checkpoints (sha256  model  file):")
    for label, f in checkpoints():
        print(f"{sha256(f)}  {label}  {Path(f).name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--system", choices=["ours", "baseline"], default="ours")
    ap.add_argument("--audio-root", help="folder that audio_path and reference_audio_path are relative to")
    ap.add_argument("--criteria", nargs="+", choices=CRITERIA, default=CRITERIA,
                    help="score only these (for debugging; a submission needs all three)")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--freeze", action="store_true", help="print the Part 4 block of freeze.txt and exit")
    args = ap.parse_args()
    if args.freeze:
        return print_freeze()
    if not (args.manifest and args.out):
        ap.error("--manifest and --out are required")
    torch.manual_seed(args.seed)
    import numpy as np
    np.random.seed(args.seed)

    df = load_manifest(args.manifest, args.audio_root)
    print(f"{len(df)} clips ({df['lang'].value_counts().to_dict()}), {int(df['pair'].sum())} minimal-pair items")

    scores, words = {}, pd.Series("", index=df.index, dtype=object)
    if "naturalness" in args.criteria:
        scores["naturalness"] = naturalness(df, args.system)
    if "pronunciation" in args.criteria:
        scores["pronunciation"], words = pronunciation(df, args.system)
    if "speaker_similarity" in args.criteria:
        scores["speaker_similarity"] = speaker_similarity(df, args.system)

    out = pd.concat([pd.DataFrame({"clip_id": df["clip_id"], "criterion": c, "score": s, "predicted_word": words})
                     for c, s in scores.items()], ignore_index=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)

    n_missing = out["score"].isna().sum()
    print(f"wrote {len(out)} rows to {args.out}; {n_missing} empty scores (missing text or reference)")
    if n_missing:
        print(out[out["score"].isna()].groupby("criterion").size().to_string())


if __name__ == "__main__":
    main()
