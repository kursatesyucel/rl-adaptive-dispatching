"""Fixed-size observation (protocol section 3) and frozen normaliser."""
from __future__ import annotations

import bisect
import json

import numpy as np

from .sim import FIFO, SPT, EDD, select

FEATURE_NAMES = [
    "q_len", "q_work", "wait_mean", "wait_max", "p_mean", "p_min", "p_max",
    "slack_mean", "slack_min", "frac_overdue", "arr_rate",
    "fifo_p", "fifo_w", "fifo_s", "spt_p", "spt_w", "spt_s", "edd_p", "edd_w", "edd_s",
]
N_FEATURES = len(FEATURE_NAMES)
RATE_WINDOW = 10.0
NO_LOG = {FEATURE_NAMES.index("frac_overdue")}
CLIP = 10.0


def raw_features(sim) -> np.ndarray:
    """Uses only information available at decision time sim.t (past arrivals, queue)."""
    t = sim.t
    q = sim.queue
    arr, p, due = sim.arr, sim.p_obs, sim.due  # estimates if information is noisy (v2)
    qa = np.fromiter((arr[j] for j in q), float, len(q))
    qp = np.fromiter((p[j] for j in q), float, len(q))
    qd = np.fromiter((due[j] for j in q), float, len(q))
    w = t - qa
    s = qd - t - qp
    # arrivals already admitted are indices < sim.next_arr; all have arrival <= t
    lo = bisect.bisect_right(arr, t - RATE_WINDOW, 0, sim.next_arr)
    w_eff = max(min(t, RATE_WINDOW), 1.0)
    rate = (sim.next_arr - lo) / w_eff
    f = [len(q), qp.sum(), w.mean(), w.max(), qp.mean(), qp.min(), qp.max(),
         s.mean(), s.min(), float((qd < t).mean()), rate]
    for r in (FIFO, SPT, EDD):
        j = select(r, q, arr, p, due)
        f += [p[j], t - arr[j], due[j] - t - p[j]]
    return np.asarray(f, dtype=np.float64)


def slog(x):
    return np.sign(x) * np.log1p(np.abs(x))


class Normalizer:
    def __init__(self, mu=None, sigma=None):
        self.mu = np.zeros(N_FEATURES) if mu is None else np.asarray(mu, float)
        self.sigma = np.ones(N_FEATURES) if sigma is None else np.asarray(sigma, float)
        self._mask = np.array([i not in NO_LOG for i in range(N_FEATURES)])

    def transform_raw(self, x):
        y = np.array(x, dtype=np.float64, copy=True)
        y[..., self._mask] = slog(y[..., self._mask])
        return y

    @classmethod
    def fit(cls, raw: np.ndarray):
        tmp = cls()
        y = tmp.transform_raw(raw)
        mu, sd = y.mean(0), y.std(0)
        sd[sd < 1e-6] = 1.0
        return cls(mu, sd)

    def __call__(self, x):
        z = (self.transform_raw(x) - self.mu) / self.sigma
        return np.clip(z, -CLIP, CLIP).astype(np.float32)

    def clip_fraction(self, raw: np.ndarray) -> np.ndarray:
        z = (self.transform_raw(raw) - self.mu) / self.sigma
        return (np.abs(z) > CLIP).mean(0)

    def save(self, path, meta=None):
        with open(path, "w") as fh:
            json.dump({"features": FEATURE_NAMES, "mu": self.mu.tolist(),
                       "sigma": self.sigma.tolist(), "clip": CLIP, "meta": meta or {}}, fh, indent=1)

    @classmethod
    def load(cls, path):
        with open(path) as fh:
            d = json.load(fh)
        assert d["features"] == FEATURE_NAMES, "feature list mismatch"
        return cls(d["mu"], d["sigma"])
