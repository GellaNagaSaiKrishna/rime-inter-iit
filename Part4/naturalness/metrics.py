"""Metrics mirroring the Part 4 evaluation (Rime.pdf p.20)."""
from itertools import combinations

import numpy as np
from scipy.stats import rankdata, spearmanr


def clip_spearman(df):
    """Agreement: Spearman between predicted score and mean listener rating, per clip."""
    # Compares rank order only, so the model's 1-5 scale and the humans' 0-100 scale don't matter
    return spearmanr(df["pred"], df["human"]).statistic


def _rank_corr(x, y):
    """Spearman correlation, or 0 if either side is constant (the official rule)."""
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return 0.0
    return np.corrcoef(rankdata(x), rankdata(y))[0, 1]


def two_listener_spearman(df, ratings, max_gap=25, min_clips=30):
    """Agreement closer to the official rule (Rime.pdf p.20). Returns (agreement, ceiling).

    Officially each clip has two listeners, and only clips where they differ by at most
    one point count. MANGO has 100+ raters per clip, so repeat that for every possible
    pair of raters and average the results. One point on the official 1-5 scale is
    25 on MANGO's 0-100 scale. ratings is the output of load_mango.

    agreement: correlation between the model and the two raters' average.
    ceiling: correlation between the two raters themselves, the best one can expect.
    """
    # One row per rater, one column per clip, in the same order as df
    scores = ratings.pivot_table(index="rater_id", columns="clip_path", values="score")
    scores = scores.reindex(columns=df["clip_path"]).to_numpy(dtype=float)
    pred = df["pred"].to_numpy()

    agreement, ceiling = [], []
    for rater1, rater2 in combinations(scores, 2):
        # Keep clips these two raters roughly agree on (a missing rating is never kept)
        keep = np.abs(rater1 - rater2) <= max_gap
        r1, r2 = rater1[keep], rater2[keep]

        # Official coverage rule: enough clips, and ratings that vary
        average = (r1 + r2) / 2
        if keep.sum() < min_clips or np.ptp(r1) == 0 or np.ptp(r2) == 0 or np.ptp(average) == 0:
            continue

        agreement.append(_rank_corr(pred[keep], average))
        ceiling.append(_rank_corr(r1, r2))

    # NaN when no rater pair qualifies, e.g. too few clips
    return (np.mean(agreement), np.mean(ceiling)) if agreement else (np.nan, np.nan)


def pairwise_acc(df):
    """Pairs of clips with the same text_id from different systems, where humans have a
    strict preference. Correct if the prediction orders them the same way; a tie is wrong."""
    correct = total = 0
    # Compare only versions of the same sentence, so just the voice differs
    for _, g in df.groupby("text_id"):
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            # +1 if humans preferred a, -1 if they preferred b, 0 if tied
            h = np.sign(a["human"] - b["human"])
            if h == 0 or a["system"] == b["system"]:
                continue
            total += 1
            correct += np.sign(a["pred"] - b["pred"]) == h
    # NaN when no pair qualifies, e.g. a tiny --limit run
    return correct / total if total else np.nan


def two_listener_pairwise_acc(df, ratings):
    """Pairwise accuracy closer to the official rule, which keeps a pair only when both
    of its two listeners strictly prefer the same clip (Rime.pdf p.20).

    MANGO has 100+ raters per clip, so imagine every possible pair of raters as the two
    listeners. Each clip pair then counts by how often two raters agree on it, and clip
    pairs that raters split on count for less. ratings is the output of load_mango.
    """
    # One row per rater, one column per clip
    scores = ratings.pivot_table(index="rater_id", columns="clip_path", values="score")

    correct = total = 0.0
    for _, g in df.groupby("text_id"):
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            if a["system"] == b["system"]:
                continue

            # Each rater's preference, using only raters who heard both clips
            diff = (scores[a["clip_path"]] - scores[b["clip_path"]]).dropna()
            n = len(diff)
            if n < 2:
                continue

            # Share of all rater pairs where both strictly prefer a, and where both prefer b
            prefer_a, prefer_b = (diff > 0).sum(), (diff < 0).sum()
            both_a = prefer_a * (prefer_a - 1) / (n * (n - 1))
            both_b = prefer_b * (prefer_b - 1) / (n * (n - 1))

            # The model earns a pair's weight only for the side it picked; a tie earns nothing
            predicted = np.sign(a["pred"] - b["pred"])
            total += both_a + both_b
            correct += both_a * (predicted == 1) + both_b * (predicted == -1)
    return correct / total if total else np.nan


def system_spearman(df):
    """Does the metric rank the systems the way listeners do (mean over clips)?"""
    # One average per system, so with 3 systems this can only be -1, -0.5, 0.5 or 1 (barring ties)
    s = df.groupby("system")[["pred", "human"]].mean()
    return spearmanr(s["pred"], s["human"]).statistic


# ---------- 95% CIs (Appendix A bootstrap, see common/bootstrap.py) ----------

def _row_corr(x, y):
    """Pearson per row, ignoring NaN (same positions in x and y); 0 when a row is constant."""
    m = ~np.isnan(x)
    xm = np.where(m, x - np.nanmean(x, 1, keepdims=True), 0.0)
    ym = np.where(m, y - np.nanmean(y, 1, keepdims=True), 0.0)
    den = np.sqrt((xm ** 2).sum(1) * (ym ** 2).sum(1))
    return np.where(den > 0, (xm * ym).sum(1) / np.where(den > 0, den, 1.0), 0.0)


def _agreement_matrix(pred, A1, A2, keep, min_clips):
    """two_listener_spearman on precomputed rater-pair matrices (rows = rater pairs, columns = clips)."""
    import warnings
    nan = np.nan
    a1, a2 = np.where(keep, A1, nan), np.where(keep, A2, nan)
    avg = (a1 + a2) / 2
    ok = keep.sum(1) >= min_clips
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for x in (a1, a2, avg):
            ok &= (np.nanmax(x, 1) - np.nanmin(x, 1)) > 0
    if not ok.any():
        return np.nan, np.nan
    p = np.where(keep[ok], pred[None, :], nan)
    rank = lambda x: rankdata(x, axis=1, nan_policy="omit")
    return (float(_row_corr(rank(p), rank(avg[ok])).mean()),
            float(_row_corr(rank(a1[ok]), rank(a2[ok])).mean()))


def two_listener_spearman_ci(df, ratings, key, max_gap=25, min_clips=30):
    """(agreement, ceiling, (ci_lo, ci_hi) of agreement), resampling clips with Appendix A draws."""
    from common.bootstrap import ci, draws
    scores = ratings.pivot_table(index="rater_id", columns="clip_path", values="score")
    S = scores.reindex(columns=df["clip_path"]).to_numpy(dtype=float)
    i, j = np.triu_indices(len(S), 1)
    A1, A2 = S[i], S[j]
    with np.errstate(invalid="ignore"):
        keep = np.abs(A1 - A2) <= max_gap
    pred = df["pred"].to_numpy(dtype=float)
    agreement, ceiling = _agreement_matrix(pred, A1, A2, keep, min_clips)
    reps = [_agreement_matrix(pred[d], A1[:, d], A2[:, d], keep[:, d], min_clips)[0]
            for d in draws(key, len(df))]
    return agreement, ceiling, ci(np.nan_to_num(reps))


def two_listener_pairwise_ci(df, ratings, key):
    """(accuracy, (ci_lo, ci_hi)) of two_listener_pairwise_acc, resampling clip pairs with Appendix A draws."""
    from common.bootstrap import ratio_ci
    scores = ratings.pivot_table(index="rater_id", columns="clip_path", values="score")
    weight, correct = [], []
    for _, g in df.sort_values("clip_path").groupby("text_id"):
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            if a["system"] == b["system"]:
                continue
            diff = (scores[a["clip_path"]] - scores[b["clip_path"]]).dropna()
            n = len(diff)
            if n < 2:
                continue
            prefer_a, prefer_b = (diff > 0).sum(), (diff < 0).sum()
            both_a = prefer_a * (prefer_a - 1) / (n * (n - 1))
            both_b = prefer_b * (prefer_b - 1) / (n * (n - 1))
            predicted = np.sign(a["pred"] - b["pred"])
            weight.append(both_a + both_b)
            correct.append(both_a * (predicted == 1) + both_b * (predicted == -1))
    if not weight:
        return np.nan, (np.nan, np.nan)
    return float(np.sum(correct) / np.sum(weight)), ratio_ci(correct, weight, key)
