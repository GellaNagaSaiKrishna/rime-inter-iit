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

Every clip gets a score for every criterion, because a missing score counts as a missing output, which sets the
whole part to 0. When a criterion's input is missing (no text and no minimal-pair words, no or unreadable reference
audio, or an unreadable clip), the score falls back to the median of that criterion's scores in the same language,
and predicted_word to "unclear". Without text, a minimal-pair clip is scored on target_word itself.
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

def lang_of(value):
    """Hindi / hi / hin / hi-IN -> hindi; Tamil / ta / tam / ta-IN -> tamil; anything else -> None."""
    v = str(value).strip().lower()
    return "hindi" if v.startswith("hi") else "tamil" if v.startswith("ta") else None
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
    df["lang"] = df["language"].map(lang_of)

    bad_lang = df.loc[df["lang"].isna(), "language"].unique()
    if len(bad_lang):
        sys.exit(f"unknown language values: {list(bad_lang)} (expected Hindi or Tamil)")
    readable = {p: readable_audio(p) for p in pd.concat([df["audio"], df["reference"]]).unique() if p}
    bad = sorted(p for p, ok in readable.items() if not ok)
    if bad:
        print(f"WARNING: {len(bad)} audio files missing or unreadable, e.g. {bad[:3]}; their scores fall back to "
              f"the language median (set --audio-root if paths are relative to another folder)")
    df["ok"] = df["audio"].map(lambda p: bool(p) and readable[p])
    df["reference"] = df["reference"].map(lambda p: p if p and readable[p] else "")
    df["pair"] = [not blank(t) and not blank(c) for t, c in zip(df["target_word"], df["contrast"])]
    # Text to score pronunciation against: the clip's text, else the minimal-pair word itself
    df["ptext"] = [t if not blank(t) else (w if p else "") for t, w, p in zip(df["text"], df["target_word"], df["pair"])]
    return df


def readable_audio(path):
    import soundfile as sf
    try:
        return Path(path).exists() and sf.info(path).frames > 0
    except Exception:
        return False


def fill_missing(scores, df):
    """Median of the criterion's scores in the same language (else overall, else 0) for clips without a score."""
    out = scores.copy()
    overall = scores.median() if scores.notna().any() else 0.0
    for lang, g in df.groupby("lang"):
        known = scores[g.index].dropna()
        out[g.index] = scores[g.index].fillna(known.median() if len(known) else overall)
    return out, int(scores.isna().sum())


def naturalness(df, system):
    from scorers import UTMOSScorer
    from ridge import RidgeNaturalness
    scorer = RidgeNaturalness() if system == "ours" else UTMOSScorer()
    scores = pd.Series(index=df.index, dtype=float)
    for lang, g in df[df["ok"]].groupby("lang"):
        scores[g.index] = scorer.score(g["audio"].tolist(), lang) if system == "ours" \
            else scorer.score(g["audio"].tolist())
    free(scorer)
    return scores


def pronunciation(df, system):
    """Pronunciation score for clips with text, and predicted_word for minimal-pair clips."""
    from pair_dev import CTCPair, WhisperMatch
    method = CTCPair() if system == "ours" else WhisperMatch()
    scores = pd.Series(index=df.index, dtype=float)
    words = pd.Series([("unclear" if p else "") for p in df["pair"]], index=df.index, dtype=object)
    # Grouped by language so the MMS adapter is switched once per language
    for lang, g in df[df["ok"]].groupby("lang"):
        code = {"hindi": "hi", "tamil": "ta"}[lang]  # the key pair_dev's methods expect
        for i, r in g.iterrows():
            if blank(r["ptext"]):
                continue
            scores[i] = method.pronunciation(r["audio"], r["ptext"], code)
            if r["pair"]:
                words[i] = method.word(r["audio"], r["text"], r["target_word"], r["contrast"], code)
    free(method)
    return scores, words


def speaker_similarity(df, system):
    scorer = speaker_scorers()["ecapa" if system == "ours" else "wavlm_sv"]()
    has_ref = (df["reference"] != "") & df["ok"]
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

    fallbacks = {}
    for c in scores:
        scores[c], fallbacks[c] = fill_missing(scores[c], df)
    out = pd.concat([pd.DataFrame({"clip_id": df["clip_id"], "criterion": c, "score": s, "predicted_word": words})
                     for c, s in scores.items()], ignore_index=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)

    assert out["score"].notna().all() and (out.loc[out["clip_id"].isin(df.loc[df["pair"], "clip_id"]),
                                                   "predicted_word"] != "").all()
    print(f"wrote {len(out)} rows to {args.out}; median fallbacks (missing input): {fallbacks}")


if __name__ == "__main__":
    main()
