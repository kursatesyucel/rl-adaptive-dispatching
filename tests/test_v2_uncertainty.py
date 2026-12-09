"""Regression and unit tests for the v2 processing-time-estimate extension."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dispatch import scenarios as S
from dispatch.evaluate import evaluate
from dispatch.policies import FixedRule
from dispatch.sim import DispatchSim, SPT
from dispatch.workload import make_stream, NS_TEST

ROOT = Path(__file__).resolve().parents[1]
BASE = {"T_arr": 300, "arrival_rate": 0.8, "processing": {"kind": "lognormal", "mean": 1.0, "cv": 1.0},
        "due_k": [2, 6], "name": "A"}


@pytest.mark.parametrize("rule,name", [(0, "FIFO"), (1, "SPT"), (2, "EDD")])
def test_v1_test_results_reproduced_exactly(rule, name):
    """With exact information the v2 code must reproduce the stored v1 test metrics bit for bit."""
    raw = pd.read_csv(ROOT / "results" / "raw" / f"test_{name}.csv", float_precision="round_trip")
    sets = S.test_sets(S.load(), include_sweeps=False)
    for sc in ("A", "B-out", "C-bimodal"):
        s = sets[sc]
        streams = S.streams(s["spec"], NS_TEST, s["scen_id"], 3)
        rows, _ = evaluate(FixedRule(rule, name), streams, s["scen_id"])
        ref = raw[raw.scenario == sc].sort_values("stream_idx").head(3)
        for r, (_, x) in zip(rows, ref.iterrows()):
            for k in ("mean_wait", "p95_wait", "max_wait", "miss_rate", "n_decisions"):
                assert r[k] == x[k], (sc, k, r[k], x[k])


def test_noise_keeps_arrivals_true_times_and_due_factors():
    exact = make_stream(BASE, 99, 0, 7)
    noisy = make_stream(dict(BASE, p_noise={"sigma": 0.6}), 99, 0, 7)
    assert exact.p_est is None
    np.testing.assert_array_equal(exact.arrival, noisy.arrival)
    np.testing.assert_array_equal(exact.processing, noisy.processing)
    # due factor k is identical: (d - a)/p_hat (noisy) == (d - a)/p (exact)
    np.testing.assert_allclose((noisy.due - noisy.arrival) / noisy.p_est,
                               (exact.due - exact.arrival) / exact.processing, rtol=1e-12)


def test_sigma_zero_equals_exact_information():
    exact = make_stream(BASE, 99, 0, 3)
    s0 = make_stream(dict(BASE, p_noise={"sigma": 0.0}), 99, 0, 3)
    np.testing.assert_allclose(s0.p_est, exact.processing)
    np.testing.assert_allclose(s0.due, exact.due)


def test_estimate_is_mean_unbiased_and_bias_scales():
    rng_ratios = []
    for i in range(40):
        js = make_stream(dict(BASE, p_noise={"sigma": 0.6}), 99, 1, i)
        rng_ratios.append(js.p_est / js.processing)
    r = np.concatenate(rng_ratios)
    assert abs(r.mean() - 1.0) < 0.03
    js = make_stream(dict(BASE, p_noise={"sigma": 0.0, "bias": 1.5}), 99, 1, 0)
    np.testing.assert_allclose(js.p_est, 1.5 * js.processing)


def test_rules_use_estimate_but_service_uses_true_time():
    js = make_stream(dict(BASE, p_noise={"sigma": 1.0}), 99, 2, 0)
    sim = DispatchSim(js)
    pending = sim.reset()
    while pending:
        c = sim.candidates()
        q = sim.queue
        assert c[SPT] == min(q, key=lambda j: (js.p_est[j], js.arrival[j], j))
        pending = sim.step(SPT)
    jt = sim.job_table()
    np.testing.assert_allclose(jt["completion_time"] - jt["start_time"], js.processing, rtol=1e-9)
