"""Our naturalness method: a small regressor trained on MANGO's own (Indian) listener ratings.

Run it with `python run_baseline.py --model ssl_ridge`.

Why: UTMOS learned "what sounds natural" from English and Japanese listeners, so it misranks
Indian speech (on Hindi it scores the human REF and the ANC anchor in the wrong order).
Here we keep a pretrained "ear" (wav2vec2) frozen and learn only a weighted sum of its features
on MANGO's train split, so the weights come from Indian listeners.

Steps:
  1. For every clip, average each wav2vec2 layer over time: 13 layers x 768 numbers (cached).
  2. Features = one layer's 768 numbers, plus the UTMOS score as one extra number.
  3. Ridge regression (a linear fit that keeps weights small) predicts the mean listener score.
  4. The layer and the ridge strength are chosen by cross-validation inside train only,
     with folds grouped by sentence, so dev and test are never looked at.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchaudio
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from data import MANGO_REVISION
from scorers import DEVICE
from volume import load_audio

RESULTS = Path(__file__).parent / "results"
SSL_MODEL = "facebook/wav2vec2-base"
SSL_REVISION = "0b5b8e868dd84f03fd87d01f9c4ff0f080fecfe8"
ALPHAS = [1, 10, 100, 1000, 10000]
# Fitted heads, committed to git so freeze.txt can hash them
HEADS = Path(__file__).parent / "checkpoints"


def clip_key(path):
    """Path inside the MANGO snapshot, e.g. audios/Hindi/FS2/x.wav.

    Older caches were made on a machine where MANGO lived under /root/.cache, so full
    paths differ between caches; this part of the path is the same everywhere.
    """
    return str(path).split(MANGO_REVISION + "/")[-1]


def load_ssl():
    from transformers import Wav2Vec2Model
    return Wav2Vec2Model.from_pretrained(SSL_MODEL, revision=SSL_REVISION).to(DEVICE).eval()


@torch.no_grad()
def clip_ssl_features(model, path):
    """Time-averaged hidden states of one clip: array of shape (13, 768)."""
    wav, sr = load_audio(path)
    # One channel at 16 kHz, as wav2vec2 was trained on
    wav = torchaudio.functional.resample(wav.mean(0), sr, 16000)
    # The base model expects each clip scaled to zero mean and unit variance
    wav = (wav - wav.mean()) / (wav.std() + 1e-7)
    out = model(wav[None].to(DEVICE), output_hidden_states=True)
    # hidden_states: 13 tensors of shape (1, frames, 768); average each over time
    return torch.stack([h[0].mean(0) for h in out.hidden_states]).cpu().numpy()


def ssl_features(paths, lang, tag=""):
    """Time-averaged wav2vec2 hidden states for each MANGO clip: array of shape (clips, 13, 768).

    Cached per language, because running the model is the slow part. tag keeps augmented
    clips (augment.TAG) in their own cache file.
    """
    cache = RESULTS / f"feats_w2v2base_{lang}{'_' + tag if tag else ''}.npz"
    feats = {}
    if cache.exists():
        saved = np.load(cache)
        feats = dict(zip(saved["keys"], saved["feats"]))

    missing = sorted({clip_key(p) for p in paths} - set(feats))
    if missing:
        model = load_ssl()
        full_path = {clip_key(p): p for p in paths}
        for key in missing:
            feats[key] = clip_ssl_features(model, full_path[key])
        RESULTS.mkdir(exist_ok=True)
        keys = sorted(feats)
        np.savez(cache, keys=np.array(keys), feats=np.stack([feats[k] for k in keys]))

    return np.stack([feats[clip_key(p)] for p in paths])


def utmos_scores(paths, lang, tag=""):
    """UTMOS score for each clip.

    Clean MANGO clips come from the baseline's cache (run `--model utmos` first). Augmented clips
    (tag set) are scored here and cached in their own file, so the baseline's cache stays as it was.
    """
    if not tag:
        cache = RESULTS / f"preds_utmos_{lang}.csv"
        if not cache.exists():
            raise FileNotFoundError(f"{cache} is missing: run `python run_baseline.py --model utmos` first")
        saved = pd.read_csv(cache)
        by_key = dict(zip(saved["clip_path"].map(clip_key), saved["pred"]))
        return np.array([by_key[clip_key(p)] for p in paths])

    cache = RESULTS / f"preds_utmos_{tag}_{lang}.csv"
    by_key = {}
    if cache.exists():
        saved = pd.read_csv(cache)
        by_key = dict(zip(saved["clip_key"], saved["pred"]))
    missing = sorted({clip_key(p) for p in paths} - set(by_key))
    if missing:
        from scorers import UTMOSScorer
        full_path = {clip_key(p): str(p) for p in paths}
        scores = UTMOSScorer().score([full_path[k] for k in missing])
        by_key.update(zip(missing, scores))
        keys = sorted(by_key)
        pd.DataFrame({"clip_key": keys, "pred": [by_key[k] for k in keys]}).to_csv(cache, index=False)
    return np.array([by_key[clip_key(p)] for p in paths])


def make_model(alpha):
    # Standardise first, so the ridge penalty treats every feature the same
    return make_pipeline(StandardScaler(), Ridge(alpha=alpha))


def features(ssl, utmos, layer):
    return np.column_stack([ssl[:, layer], utmos])


def clip_inputs(df, lang, tag=""):
    return ssl_features(df["clip_path"].tolist(), lang, tag), utmos_scores(df["clip_path"], lang, tag)


def fit_head(clips, split, lang, noise_aug=False):
    """Fit on MANGO's train split. Returns (head, df, ssl, utmos) where head = {layer, alpha, model}.

    clips: one row per clip with clip_path, text_id and human (mean listener score).
    split: text_id -> train/dev/test, from data.get_split.
    noise_aug: also train on noisy copies of the train clips (augment.py), labelled with the clean
    clip's score. CV then scores each setting on the held-out clean clips and on their noisy
    copies, and picks the best average, so the choice rewards robustness as well as accuracy.
    """
    df = clips.merge(split, on="text_id").reset_index(drop=True)
    ssl, utmos = clip_inputs(df, lang)
    train = (df["split"] == "train").to_numpy()
    y, groups = df["human"].to_numpy(), df["text_id"].to_numpy()

    # Training rows: clean train clips, plus their noisy copies when augmenting
    X_ssl, X_utmos, y_tr, g_tr = ssl[train], utmos[train], y[train], groups[train]
    is_noisy = np.zeros(train.sum(), bool)
    if noise_aug:
        from augment import TAG, noisy_copies
        noisy = noisy_copies(df[train])
        n_ssl, n_utmos = clip_inputs(noisy, lang, TAG)
        X_ssl, X_utmos = np.concatenate([X_ssl, n_ssl]), np.concatenate([X_utmos, n_utmos])
        y_tr = np.concatenate([y_tr, noisy["human"].to_numpy()])
        g_tr = np.concatenate([g_tr, noisy["text_id"].to_numpy()])
        is_noisy = np.concatenate([is_noisy, np.ones(len(noisy), bool)])

    # Pick the layer and ridge strength with 5-fold CV inside train. Each fold holds out
    # whole sentences (with all their noisy copies), so the score measures generalisation to new sentences.
    folds = list(GroupKFold(n_splits=5).split(np.zeros(len(y_tr)), groups=g_tr))
    best = None
    for layer in range(ssl.shape[1]):
        X = features(X_ssl, X_utmos, layer)
        for alpha in ALPHAS:
            fold_srcc = []
            for fit_idx, val_idx in folds:
                model = make_model(alpha).fit(X[fit_idx], y_tr[fit_idx])
                pred = model.predict(X[val_idx])
                per_kind = [spearmanr(pred[k], y_tr[val_idx][k]).statistic
                            for k in (~is_noisy[val_idx], is_noisy[val_idx]) if k.sum() > 2]
                fold_srcc.append(np.mean(per_kind))
            cv = float(np.mean(fold_srcc))
            if best is None or cv > best[0]:
                best = (cv, layer, alpha)

    cv, layer, alpha = best
    print(f"{lang}: chose wav2vec2 layer {layer}, alpha {alpha} (train CV Spearman {cv:.3f}"
          f"{', mean of clean and noisy' if noise_aug else ''})")

    # Refit on all training rows with the chosen settings
    model = make_model(alpha).fit(features(X_ssl, X_utmos, layer), y_tr)
    return {"layer": layer, "alpha": alpha, "model": model, "noise_aug": noise_aug}, df, ssl, utmos


def ridge_preds(clips, split, lang, save_head=False, noise_aug=False, extra=None):
    """Train on MANGO's train split, predict every clip. Returns columns clip_path, pred.
    With save_head, also writes the fitted head to HEADS/ridge_<lang>.joblib for evaluate.py.
    extra: more clips to predict (e.g. noisy copies for --noisy-eval); their rows are appended."""
    head, df, ssl, utmos = fit_head(clips, split, lang, noise_aug)
    if save_head:
        import joblib
        HEADS.mkdir(exist_ok=True)
        joblib.dump(head, HEADS / f"ridge_{lang}.joblib")
        print(f"saved {HEADS / f'ridge_{lang}.joblib'}")
    pred = head["model"].predict(features(ssl, utmos, head["layer"]))
    out = pd.DataFrame({"clip_path": df["clip_path"], "pred": pred})
    if extra is not None:
        from augment import TAG
        e_ssl, e_utmos = clip_inputs(extra, lang, TAG)
        out = pd.concat([out, pd.DataFrame({"clip_path": extra["clip_path"],
                                            "pred": head["model"].predict(features(e_ssl, e_utmos, head["layer"]))})])
    return out


class RidgeNaturalness:
    """The saved head applied to any clips: wav2vec2 layer + UTMOS -> predicted MUSHRA (0-100)."""
    def __init__(self):
        import joblib
        from scorers import UTMOSScorer
        self.heads = {lang: joblib.load(HEADS / f"ridge_{lang}.joblib") for lang in ("hindi", "tamil")}
        self.ssl = load_ssl()
        self.utmos = UTMOSScorer()

    def score(self, paths, lang):
        head = self.heads[lang]
        ssl = np.stack([clip_ssl_features(self.ssl, p) for p in paths])
        return head["model"].predict(features(ssl, self.utmos.score(paths), head["layer"]))
