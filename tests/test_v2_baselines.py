"""Tests for the v2 baselines and oracles."""
import numpy as np

from dispatch.baselines_v2 import (JobRule, RolloutOracle, TabularSelector, exact_oracle,
                                   exact_oracle_bruteforce, q_bin, run_job_rule)
from dispatch.sim import DispatchSim, SPT, run_policy
from dispatch.workload import make_stream

SPEC = {"T_arr": 25, "arrival_rate": 0.95, "processing": {"kind": "lognormal", "mean": 1.0, "cv": 1.0},
        "due_k": [2, 6], "name": "t"}


def test_clone_is_independent():
    js = make_stream(SPEC, 98, 0, 0)
    sim = DispatchSim(js)
    sim.reset()
    c = sim.clone()
    q0, w0 = list(sim.queue), sim.wait_integral
    while c.step(SPT):
        pass
    assert sim.queue == q0 and sim.wait_integral == w0 and not sim.done


def test_exact_dp_equals_bruteforce_and_bounds():
    small = dict(SPEC, T_arr=12)
    for i in range(25):
        js = make_stream(small, 98, 1, i)
        W, _ = exact_oracle(js)
        Wb = exact_oracle_bruteforce(js)
        assert abs(W - Wb) < 1e-9
        ro = run_policy(js, RolloutOracle()).wait_integral
        spt = run_policy(js, lambda s: SPT).wait_integral
        assert W <= ro + 1e-9 <= spt + 2e-9


def test_rollout_never_worse_than_spt():
    spec = dict(SPEC, T_arr=150)
    for i in range(10):
        js = make_stream(spec, 98, 2, i)
        assert run_policy(js, RolloutOracle()).wait_integral <= run_policy(js, lambda s: SPT).wait_integral + 1e-9


def test_tabular_all_spt_and_aging_zero_equal_spt():
    js = make_stream(dict(SPEC, T_arr=150), 98, 3, 0)
    spt = run_policy(js, lambda s: SPT).wait_integral
    assert run_policy(js, TabularSelector([1] * 5)).wait_integral == spt
    assert run_job_rule(js, JobRule("aging", 0.0)).wait_integral == spt
    assert [q_bin(q) for q in (2, 3, 4, 5, 8, 9, 16, 17, 100)] == [0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_srpt_bound_below_exact_and_equal_when_no_contention():
    from dispatch.baselines_v2 import srpt_lower_bound
    from dispatch.workload import stream_from_lists
    small = dict(SPEC, T_arr=12)
    for i in range(25):
        js = make_stream(small, 98, 4, i)
        assert srpt_lower_bound(js) <= exact_oracle(js)[0] + 1e-9
    js = stream_from_lists([0, 5, 10], [1, 1, 1], [9, 9, 9])
    assert srpt_lower_bound(js) == 0.0
    js = stream_from_lists([0, 0], [2, 1], [9, 9])           # optimal: short job first -> waiting 1
    assert abs(srpt_lower_bound(js) - 1.0) < 1e-12
