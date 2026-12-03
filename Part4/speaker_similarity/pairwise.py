"""Speaker-similarity check that mirrors the official pairwise setup, without listener ratings.

MANGO has the same speakers as real recordings (REF) and as speaker-specific TTS (FS2, VITS, ST2).
For every sentence we pick one reference: a REF recording of the same speaker, different sentence.
All four versions of the sentence are scored against that shared reference. A listener asked
"does this sound like the reference speaker?" should rate the real recording highest, so
  real_over_clone  share of (REF, TTS) pairs of the same sentence where REF scores higher (ties wrong)
  same_vs_diff_auc AUC of same-speaker REF clips against different-speaker REF clips

Cohort normalisation (our method): a clip's score is standardised by its similarity to a cohort of
other speakers' real recordings, s' = (s - mean_cohort) / std_cohort. TTS voices tend to resemble
many speakers ("average" voices), which inflates raw cosine; the cohort exposes that.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def shared_reference_trials(corpus, seed=42):
    rng = np.random.default_rng(seed)
    refs = corpus[corpus["system"] == "REF"]
    rows = []
    for text_id, g in corpus.groupby("text_id"):
        spk = g["speaker"].iloc[0]
        pool = refs[(refs.speaker == spk) & (refs.text_id != text_id)]
        ref = pool.iloc[rng.integers(len(pool))].path
        other = refs[refs.speaker != spk]
        diff_ref = other.iloc[rng.integers(len(other))].path
        for c in g.itertuples():
            rows.append({"text_id": text_id, "clip": c.path, "system": c.system, "speaker": spk,
                         "ref": ref, "diff_ref": diff_ref})
    return pd.DataFrame(rows)


def cohort_stats(scorer, clips, cohort):
    """Mean and std of each clip's similarity to the cohort recordings."""
    E = np.stack([scorer.embed(c).numpy() for c in cohort])
    stats = {}
    for c in clips:
        s = E @ scorer.embed(c).numpy()
        stats[c] = (s.mean(), s.std() + 1e-6)
    return stats


def evaluate(t, scores, diff_scores, key=None):
    t = t.assign(score=scores, diff_score=diff_scores)
    outcomes = []  # one per (REF, TTS) pair of the same sentence, in a fixed order
    for _, g in t.sort_values(["text_id", "system"]).groupby("text_id"):
        real = g[g.system == "REF"]["score"]
        if real.empty:
            continue
        for s in g[g.system != "REF"]["score"]:
            outcomes.append(float(real.iloc[0] > s))
    wins, total = sum(outcomes), len(outcomes)
    ref_rows = t[t.system == "REF"]
    auc = roc_auc_score([1] * len(ref_rows) + [0] * len(ref_rows),
                        list(ref_rows["score"]) + list(ref_rows["diff_score"]))
    out = {"real_over_clone": wins / total, "n_pairs": total, "same_vs_diff_auc": auc}
    if key:  # 95% CI over pairs (Appendix A draws, seed 0), the same draws for every scorer
        from common.bootstrap import proportion_ci
        out["ci_lo"], out["ci_hi"] = proportion_ci(outcomes, key)
    return out


def run(scorer, corpus, cohort_size=60, seed=42, key=None):
    t = shared_reference_trials(corpus, seed)
    raw = scorer.score(t["clip"], t["ref"])
    raw_diff = scorer.score(t["clip"], t["diff_ref"])
    out = {"raw": evaluate(t, raw, raw_diff, key)}
    rng = np.random.default_rng(seed)
    refs = corpus[corpus["system"] == "REF"]
    norm, norm_diff = [], []
    cache = {}
    for r, s, sd in zip(t.itertuples(), raw, raw_diff):
        if r.speaker not in cache:  # cohort: real recordings of every other speaker
            pool = refs[refs.speaker != r.speaker].path.tolist()
            cohort = list(rng.choice(pool, size=min(cohort_size, len(pool)), replace=False))
            cache[r.speaker] = cohort_stats(scorer, t.loc[t.speaker == r.speaker, "clip"].tolist(), cohort)
        mu, sdv = cache[r.speaker][r.clip]
        norm.append((s - mu) / sdv)
        norm_diff.append((sd - mu) / sdv)
    out["cohort"] = evaluate(t, np.array(norm), np.array(norm_diff), key)
    return out
