"""Metrics mirroring the Part 4 evaluation (Rime.pdf p.20)."""
from itertools import combinations

import numpy as np
from scipy.stats import spearmanr


def clip_spearman(df):
    """Agreement: Spearman between predicted score and mean listener rating, per clip."""
    return spearmanr(df["pred"], df["human"]).statistic


def pairwise_acc(df):
    """Pairs of clips with the same text_id from different systems, where humans have a
    strict preference. Correct if the prediction orders them the same way; a tie is wrong."""
    correct = total = 0
    for _, g in df.groupby("text_id"):
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            h = np.sign(a["human"] - b["human"])
            if h == 0 or a["system"] == b["system"]:
                continue
            total += 1
            correct += np.sign(a["pred"] - b["pred"]) == h
    return correct / total if total else np.nan


def system_spearman(df):
    """Does the metric rank the systems the way listeners do (mean over clips)?"""
    s = df.groupby("system")[["pred", "human"]].mean()
    return spearmanr(s["pred"], s["human"]).statistic
