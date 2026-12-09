"""Paired, two-level (training seed x test stream) bootstrap (protocol section 10).

A learned configuration is a matrix W[s, j] (seeds x streams); a fixed rule a vector V[j].
Bootstrap replicate b draws multinomial counts over seeds (c_b) and over streams (d_b);
the SAME stream counts d_b are used for every method compared in one call (pairing).
theta_b = c_b^T W d_b / (S * n).
"""
from __future__ import annotations

import numpy as np

B_DEFAULT = 10_000


def _counts(rng, B, n):
    return rng.multinomial(n, np.full(n, 1.0 / n), size=B).astype(np.float64)


def boot_mean(mats, B=B_DEFAULT, seed=0, combine=None):
    """mats: list of arrays, each (S_k, n) (fixed rules: shape (1, n)) on the SAME n streams.
    combine: function of the list of per-matrix replicate means -> statistic replicate.
    Returns (point, lo, hi, replicates)."""
    rng = np.random.default_rng(seed)
    n = mats[0].shape[1]
    assert all(m.shape[1] == n for m in mats)
    d = _counts(rng, B, n) / n                                  # shared stream weights
    reps, points = [], []
    for m in mats:
        S = m.shape[0]
        c = _counts(rng, B, S) / S if S > 1 else np.ones((B, 1))
        reps.append(np.einsum("bs,sj,bj->b", c, m, d))
        points.append(m.mean())
    combine = combine or (lambda xs: xs[0])
    rep = combine(reps)
    pt = combine([np.asarray(p) for p in points])
    lo, hi = np.percentile(rep, [2.5, 97.5])
    return float(pt), float(lo), float(hi), rep


def diff(a, b, **kw):
    return boot_mean([a, b], combine=lambda x: x[0] - x[1], **kw)


def rel(a, b, **kw):
    """a/b - 1 (relative loss of a w.r.t. b)."""
    return boot_mean([a, b], combine=lambda x: x[0] / x[1] - 1.0, **kw)


def signflip_p(a, b, n_perm=20_000, seed=0):
    """Paired sign-flip permutation test on per-stream differences of seed-averaged values.
    Conditional on the trained models (does not capture seed uncertainty)."""
    rng = np.random.default_rng(seed)
    dlt = a.mean(0) - b.mean(0)
    obs = abs(dlt.mean())
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(dlt)))
    null = np.abs((signs * dlt).mean(1))
    return float((1 + (null >= obs - 1e-15).sum()) / (n_perm + 1))


def holm(pvals: dict) -> dict:
    keys = sorted(pvals, key=pvals.get)
    m, out, run = len(keys), {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * pvals[k]))
        out[k] = run
    return out
