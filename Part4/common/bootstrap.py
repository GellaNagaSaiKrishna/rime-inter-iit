"""Appendix A bootstrap for development results: 95% CIs from 1,000 hash-based replicates.

Same procedure as score.py (item positions from SHA-256 of 'seed|bootstrap|key|r|j', CI endpoints at
sorted positions 24 and 974). Development CIs use seed 0 and keys starting with 'dev/', so they never
coincide with the official ones.
"""
import hashlib

import numpy as np

SEED = 0
N_REPLICATES = 1000


def draws(key, n, seed=SEED):
    """(1000, n) item positions; replicate r, draw j -> sha256('seed|bootstrap|key|r|j') mod n."""
    return np.array([[int(hashlib.sha256(f"{seed}|bootstrap|{key}|{r}|{j}".encode()).hexdigest(), 16) % n
                      for j in range(n)] for r in range(1, N_REPLICATES + 1)], dtype=np.int64)


def ci(values):
    """Sorted replicate values at zero-based positions 24 and 974, no interpolation."""
    v = np.sort(np.asarray(values, dtype=float))
    return float(v[24]), float(v[974])


def proportion_ci(outcomes, key):
    """CI of the mean of per-item outcomes (e.g. 1 = correct), resampling items."""
    o = np.asarray(outcomes, dtype=float)
    return ci(o[draws(key, len(o))].mean(1))


def ratio_ci(num, den, key):
    """CI of sum(num) / sum(den), resampling items (weighted accuracies)."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    d = draws(key, len(num))
    return ci(num[d].sum(1) / np.maximum(den[d].sum(1), 1e-12))
