"""Workload generator: scenario specifications, seeded job streams.

All distributions are documented in protocol/PROTOCOL.md section 5.
A *scenario spec* is a plain dict (YAML-serialisable). Parameters given as
[lo, hi] lists are sampled uniformly per stream from that stream's own RNG.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import numpy as np

BASE_ENTROPY = 20261207
NS_TRAIN, NS_VAL, NS_TEST, NS_PILOT, NS_NORM, NS_ACTION = 1, 2, 3, 4, 5, 9
# revision v2 namespaces (protocol v2): new test set, small exact-oracle instances, latency benchmark
NS_BENCH, NS_TEST_V2, NS_SMALL_V2 = 8, 10, 11
NS_TEST_V3 = 12  # revision v3 independent test set (protocol v3)


@dataclass
class JobStream:
    arrival: np.ndarray      # sorted, float64
    processing: np.ndarray   # > 0
    due: np.ndarray
    meta: dict               # realised scenario parameters
    p_est: Optional[np.ndarray] = None  # v2: processing-time ESTIMATE seen by rules/agent (None = exact)

    @property
    def n(self) -> int:
        return len(self.arrival)


def stream_rng(ns: int, scen_id: int, idx: int) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence([BASE_ENTROPY, ns, scen_id, idx]))


def _draw(rng, v):
    """Scalar or [lo, hi] uniform range."""
    if isinstance(v, (list, tuple)):
        return float(rng.uniform(v[0], v[1]))
    return float(v)


def lognormal_params(mean: float, cv: float):
    s2 = np.log1p(cv ** 2)
    return np.log(mean) - s2 / 2.0, np.sqrt(s2)


def sample_processing(rng, spec: dict, n: int, realised: dict) -> np.ndarray:
    kind = spec["kind"]
    if kind == "lognormal":
        mean = _draw(rng, spec.get("mean", 1.0))
        cv = _draw(rng, spec["cv"])
        realised.update(p_kind="lognormal", p_mean=mean, p_cv=cv)
        mu, sig = lognormal_params(mean, cv)
        return rng.lognormal(mu, sig, size=n)
    if kind == "bimodal":
        q = spec["p_long"]
        ms, ml, k = spec["mean_short"], spec["mean_long"], spec["shape"]
        realised.update(p_kind="bimodal", p_mean=(1 - q) * ms + q * ml)
        long_ = rng.random(n) < q
        short = rng.gamma(k, ms / k, size=n)
        lng = rng.gamma(k, ml / k, size=n)
        return np.where(long_, lng, short)
    if kind == "deterministic":  # tests only
        realised.update(p_kind="deterministic", p_mean=spec["value"])
        return np.full(n, float(spec["value"]))
    raise ValueError(f"unknown processing kind {kind}")


def rate_segments(spec: dict, rng, T: float, realised: dict):
    """Piecewise-constant arrival-rate segments [(start, end, rate)]."""
    lam = _draw(rng, spec["arrival_rate"])
    realised["arrival_rate"] = lam
    b = spec.get("burst")
    if not b:
        return [(0.0, T, lam)]
    m = _draw(rng, b["mult"])
    D = _draw(rng, b["dur"])
    if "start" in b:
        s = _draw(rng, b["start"])
    else:
        s = float(rng.uniform(b.get("start_frac", [0.2, 0.6])[0] * T, b.get("start_frac", [0.2, 0.6])[1] * T))
    e = min(s + D, T)
    realised.update(burst_mult=m, burst_dur=e - s, burst_start=s)
    segs = [(0.0, s, lam), (s, e, lam * m), (e, T, lam)]
    return [sg for sg in segs if sg[1] > sg[0]]


def poisson_piecewise(rng, segs) -> np.ndarray:
    out = []
    for s, e, r in segs:
        if r <= 0:
            continue
        # expected count + margin; vectorised draw of exponentials then cumulate
        t = s
        while True:
            k = max(16, int((e - t) * r * 1.3) + 16)
            gaps = rng.exponential(1.0 / r, size=k)
            ts = t + np.cumsum(gaps)
            inside = ts[ts < e]
            out.append(inside)
            if len(inside) < k:
                break
            t = ts[-1]
    return np.concatenate(out) if out else np.zeros(0)


def generate(spec: dict, rng: np.random.Generator) -> JobStream:
    """Generate one job stream from a scenario spec.

    spec keys: T_arr, arrival_rate, [burst], processing, due_k.
    Order of RNG use is fixed: rates/burst params, arrivals, processing, due factors.
    """
    T = float(spec["T_arr"])
    realised = {"scenario": spec.get("name", "?")}
    segs = rate_segments(spec, rng, T, realised)
    arr = poisson_piecewise(rng, segs)
    n = len(arr)
    p = sample_processing(rng, spec["processing"], n, realised)
    k_lo, k_hi = spec["due_k"]
    k = rng.uniform(k_lo, k_hi, size=n)
    p_est = None
    noise = spec.get("p_noise")
    if noise:
        # v2 (protocol v2, E5): multiplicative log-normal estimation error, drawn AFTER all v1 draws so
        # arrivals, true processing times and due factors are identical to the exact-information stream.
        #   p_est = bias * p * exp(eps - sigma^2/2),  eps ~ N(0, sigma^2)   =>  E[p_est | p] = bias * p
        sig = float(noise.get("sigma", 0.0))
        bias = float(noise.get("bias", 1.0))
        eps = rng.normal(0.0, sig, size=n) if sig > 0 else np.zeros(n)
        p_est = bias * p * np.exp(eps - 0.5 * sig ** 2)
        realised.update(p_noise_sigma=sig, p_noise_bias=bias)
    # due dates are set from the information available to the scheduler (the estimate), so that they
    # cannot leak the true processing time (audit item C1). Exact information: identical to v1.
    due = arr + k * (p if p_est is None else p_est)
    realised["n_jobs"] = n
    return JobStream(arr, p, due, realised, p_est)


def generate_mixture(mix: dict, rng: np.random.Generator) -> JobStream:
    """mix = {'components': [spec,...], 'probs': [...]}; draws component then stream."""
    probs = np.asarray(mix["probs"], float)
    c = int(rng.choice(len(probs), p=probs / probs.sum()))
    js = generate(mix["components"][c], rng)
    js.meta["component"] = c
    return js


def make_stream(spec: dict, ns: int, scen_id: int, idx: int) -> JobStream:
    rng = stream_rng(ns, scen_id, idx)
    if "components" in spec:
        return generate_mixture(spec, rng)
    return generate(spec, rng)


def stream_from_lists(arrival, processing, due) -> JobStream:
    """Hand-made streams for unit tests (must be sorted by arrival)."""
    a = np.asarray(arrival, float)
    order = np.argsort(a, kind="stable")
    return JobStream(a[order], np.asarray(processing, float)[order],
                     np.asarray(due, float)[order], {"scenario": "manual"})
