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
