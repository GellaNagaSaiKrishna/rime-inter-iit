"""Architecture route, step 1: learn a language-neutral speaker embedding with INLP (Ravfogel et al., ACL 2020).

Maya3 conditions on a 192-d ECAPA speaker embedding (the speaker memory). Our mid-term ablation showed this path
carries identity *and* hurts target-language intelligibility (removing it lowered Hindi CER 0.038 -> 0.026).
Hypothesis: the embedding also encodes the enrollment language, and that language cue pulls the output toward the
source language's sounds. INLP removes every linear direction that predicts language, and keeps the rest.

Data: FLEURS dev split (real read speech, many speakers) in hi, ta, en; disjoint from the FLEURS test split used
for the dev set. We hold out 20% of clips to measure language-ID accuracy before and after projection, and check that
gender (a speaker trait we want to keep) stays predictable.

Output: inlp.npz with mean `mu` and projections `P_k` after k iterations (k = 1..K), plus inlp_stats.json.
Apply: e' = normalize(P_k @ (e - mu) + mu).

usage: python inlp.py --fleurs <dir> --out <dir> [--iters 8]"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch

ap = argparse.ArgumentParser()
ap.add_argument("--fleurs", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=8)
ap.add_argument("--max-per-lang", type=int, default=600)
a = ap.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
LANGS = {"hi_in": 0, "ta_in": 1, "en_us": 2}
torch.manual_seed(0)
rng = np.random.default_rng(0)


def read_tsv(p):
    # FLEURS tsv: id, file_name, raw_transcription, transcription, phonemes, num_samples, gender (no header)
    return [r for r in csv.reader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)]


emb_cache = out / "ecapa_fleurs_dev.npz"
if emb_cache.exists():
    z = np.load(emb_cache)
    X, y, g = z["X"], z["y"], z["g"]
else:
    from maya3 import hub
    from maya3.api import Ecapa, load_audio
    ecapa = Ecapa(hub.resolve("maya-research/maya2-native")["ecapa_dir"], "cuda")
    X, y, g = [], [], []
    for l, li in LANGS.items():
        rows = read_tsv(Path(a.fleurs) / l / "dev.tsv")
        rng.shuffle(rows)
        n = 0
        for r in rows:
            p = Path(a.fleurs) / l / "dev" / r[1]
            if not p.exists():
                continue
            X.append(ecapa(load_audio(str(p))))
            y.append(li)
            g.append(1 if r[6].strip().upper().startswith("F") else 0)
            n += 1
            if n >= a.max_per_lang:
                break
        print(l, n, "clips")
    X, y, g = np.stack(X).astype(np.float32), np.array(y), np.array(g)
    np.savez(emb_cache, X=X, y=y, g=g)

# held-out split, stratified by language
idx = rng.permutation(len(y))
te = np.zeros(len(y), bool)
for li in range(3):
    m = idx[y[idx] == li]
    te[m[: len(m) // 5]] = True
tr = ~te
mu = X[tr].mean(0)
Xc = X - mu


def fit_linear(Z, t, n_cls, steps=300):
    """Multinomial logistic regression (L2 1e-3) with LBFGS; returns weight matrix (n_cls, d) and a predictor."""
    Zt, tt = torch.tensor(Z), torch.tensor(t)
    W = torch.zeros(n_cls, Z.shape[1], requires_grad=True)
    b = torch.zeros(n_cls, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], lr=1, max_iter=steps, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(Zt @ W.T + b, tt) + 1e-3 * (W ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    Wd, bd = W.detach().numpy(), b.detach().numpy()
    return Wd, lambda Q: (Q @ Wd.T + bd).argmax(1)


def acc(P, t):
    """Held-out accuracy of a fresh linear probe trained on projected train data (the honest INLP test)."""
    n = int(t.max()) + 1
    _, pred = fit_linear(Xc[tr] @ P.T, t[tr], n)
    return float((pred(Xc[te] @ P.T) == t[te]).mean())


def rowspace_proj(W):
    """Projection onto the row space of W."""
    q, _ = np.linalg.qr(W.T)
    return q @ q.T


d = X.shape[1]
I = np.eye(d, dtype=np.float32)
stats = {"n_train": int(tr.sum()), "n_test": int(te.sum()), "chance_lang": float(np.bincount(y[te]).max() / te.sum()),
         "chance_gender": float(max(g[te].mean(), 1 - g[te].mean())), "iters": []}
stats["iters"].append({"k": 0, "dims_removed": 0, "lang_acc": acc(I, y), "gender_acc": acc(I, g)})
print(stats["iters"][-1])
rows_all = np.zeros((0, d), np.float32)
Ps = {}
P = I.copy()
for k in range(1, a.iters + 1):
    W, _ = fit_linear(Xc[tr] @ P.T, y[tr], 3)
    rows_all = np.vstack([rows_all, W])
    P = (I - rowspace_proj(rows_all)).astype(np.float32)   # nullspace of all classifiers so far
    Ps[f"P_{k}"] = P
    s = {"k": k, "dims_removed": int(np.linalg.matrix_rank(rows_all)), "lang_acc": acc(P, y), "gender_acc": acc(P, g)}
    stats["iters"].append(s)
    print(s)

np.savez(out / "inlp.npz", mu=mu, **Ps)
json.dump(stats, open(out / "inlp_stats.json", "w"), indent=1)
