"""Revision v3: independent verification of the exact oracle, Oracle-Rollout and the SRPT bound."""
import numpy as np
import pytest

from dispatch.baselines_v2 import RolloutOracle, exact_oracle, exact_oracle_bruteforce, srpt_lower_bound
from dispatch.oracles_v3 import (Budget, action_values, exact_oracle_policy, nonpreemptive_optimum_bruteforce,
                                 replay, srpt_schedule, srpt_total_waiting, true_information)
from dispatch.sim import DispatchSim, EDD, FIFO, SPT, run_policy
from dispatch.workload import make_stream, stream_from_lists

BASE = {"T_arr": 10, "arrival_rate": 0.95, "processing": {"kind": "lognormal", "mean": 1.0, "cv": 1.0},
        "due_k": [2, 6], "name": "t"}
NOISY = dict(BASE, p_noise={"sigma": 0.5})
BURSTY = dict(BASE, burst={"mult": 2.5, "dur": 5}, T_arr=12)


def _streams():
    out = [make_stream(BASE, 97, 0, i) for i in range(12)]
    out += [make_stream(NOISY, 97, 1, i) for i in range(12)]
    out += [make_stream(BURSTY, 97, 2, i) for i in range(6)]
    rng = np.random.default_rng(5)
    for _ in range(10):  # integer arrivals and processing times: simultaneous events and ties in p and due
        n = int(rng.integers(4, 9))
        a = np.sort(rng.integers(0, 6, n)).astype(float)
        p = rng.integers(1, 3, n).astype(float)
        d = a + rng.integers(1, 4, n).astype(float)
        out.append(stream_from_lists(a, p, d))
    return out


STREAMS = _streams()


def _W(js, rule):
    return run_policy(js, lambda s: rule).wait_integral


@pytest.mark.parametrize("i", range(len(STREAMS)))
def test_exact_dp_bruteforce_replay_and_inequalities(i):
    js = STREAMS[i]
    W, nodes, pol = exact_oracle_policy(js)
    Wv2, _ = exact_oracle(js)
    Wb = exact_oracle_bruteforce(js)
    assert abs(W - Wb) < 1e-9 and abs(W - Wv2) < 1e-9            # DP == enumeration == v2 implementation
    assert abs(replay(js, pol).wait_integral - W) < 1e-9          # returned sequence reproduces the value
    Wr = run_policy(js, RolloutOracle()).wait_integral
    for Wp in (Wr, _W(js, SPT), _W(js, FIFO), _W(js, EDD)):
        assert W <= Wp + 1e-9
    assert Wr <= _W(js, SPT) + 1e-9
    rng = np.random.default_rng(i)
    for _ in range(5):                                            # random rule sequences are feasible too
        assert W <= run_policy(js, lambda s: int(rng.integers(3))).wait_integral + 1e-9
    lb = srpt_total_waiting(js.arrival, js.processing)
    assert abs(lb - srpt_lower_bound(js)) < 1e-9                   # independent re-implementation agrees
    assert lb <= W + 1e-9
    if js.n <= 8:
        Wnp = nonpreemptive_optimum_bruteforce(js.arrival, js.processing)
        assert lb <= Wnp + 1e-9 <= W + 2e-9                        # relaxation <= unrestricted NP opt <= rule opt


def test_exact_action_values_consistent_with_dp():
    for js in STREAMS[:8]:
        W, _, _ = exact_oracle_policy(js)
        sim = DispatchSim(js)
        if not sim.reset():
            continue
        av = action_values(sim, mode="exact")
        assert abs(sim.wait_integral + min(v for v, _ in av.values()) - W) < 1e-9
        ro = action_values(sim, mode="rollout")
        for j in av:                      # exact continuation is never worse than SPT continuation
            assert av[j][0] <= ro[j][0] + 1e-9


def test_srpt_hand_computed():
    # job0 (a=0,p=3) is preempted at t=1 by job1 (a=1,p=1): C1=2, C0=4; waiting 1 + 0 = 1
    assert np.allclose(srpt_schedule([0, 1], [3, 1]), [4, 2])
    assert abs(srpt_total_waiting([0, 1], [3, 1]) - 1.0) < 1e-12
    # best non-preemptive schedule waits 2 (either order), so the relaxation is strictly lower here
    assert abs(nonpreemptive_optimum_bruteforce([0, 1], [3, 1]) - 2.0) < 1e-12
    # no preemption when remaining work is shorter: C=(2,4), waiting 0 + 1
    assert abs(srpt_total_waiting([0, 1], [2, 2]) - 1.0) < 1e-12
    # all jobs at time 0: SRPT = SPT = non-preemptive optimum (waiting 0+1+3 = 4)
    assert abs(srpt_total_waiting([0, 0, 0], [3, 1, 2]) - 4.0) < 1e-12
    js = stream_from_lists([0, 0, 0], [3, 1, 2], [9, 9, 9])
    assert abs(_W(js, SPT) - 4.0) < 1e-12
    # preempted job waits twice: job0 (0,4) runs [0,1), job1 (1,1) [1,2), job0 [2,3), job2 (3,0.5) [3,3.5),
    # job0 [3.5,5.5); waiting job0 = 5.5-0-4 = 1.5, others 0
    assert np.allclose(srpt_schedule([0, 1, 3], [4, 1, 0.5]), [5.5, 2, 3.5])
    assert abs(srpt_total_waiting([0, 1, 3], [4, 1, 0.5]) - 1.5) < 1e-12


def test_budget_exhaustion_raises():
    js = make_stream(dict(BASE, T_arr=60), 97, 3, 0)
    with pytest.raises(Budget):
        exact_oracle_policy(js, max_nodes=5)


def test_zero_decision_stream():
    js = stream_from_lists([0, 5], [1, 1], [3, 8])      # never two jobs waiting
    W, nodes, pol = exact_oracle_policy(js)
    assert W == 0.0 and nodes == 0 and pol == {}


def test_true_information_changes_only_rule_inputs():
    js = make_stream(NOISY, 97, 4, 0)
    jt = true_information(js)
    assert jt.p_est is None and np.array_equal(jt.processing, js.processing) and np.array_equal(jt.due, js.due)
    sim = DispatchSim(jt)
    assert sim.p_obs is sim.p
