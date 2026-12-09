"""Simulator validation tests (protocol section 11). Hand-computed expectations in comments."""
import numpy as np
import pytest

from dispatch.sim import FIFO, SPT, EDD, DispatchSim, run_policy, select
from dispatch.metrics import episode_metrics
from dispatch.workload import stream_from_lists, make_stream, NS_TRAIN, NS_TEST
from dispatch.env import DispatchEnv, StreamSampler
from dispatch.features import raw_features, Normalizer, FEATURE_NAMES


def fixed(rule):
    return lambda sim: rule


# ---------------------------------------------------------------- rule choice
def test_rule_selection_basic():
    arr, p, due = [0, 1, 2], [5, 1, 3], [20, 10, 6]
    q = [0, 1, 2]
    assert select(FIFO, q, arr, p, due) == 0
    assert select(SPT, q, arr, p, due) == 1
    assert select(EDD, q, arr, p, due) == 2


def test_rule_ties():
    # SPT tie on p: earlier arrival wins; equal arrival: smaller id wins
    arr, p, due = [1, 0, 0], [2, 2, 2], [5, 5, 5]
    q = [0, 1, 2]
    assert select(SPT, q, arr, p, due) == 1
    assert select(EDD, q, arr, p, due) == 1
    assert select(FIFO, q, arr, p, due) == 1
    arr2 = [0, 0, 0]
    assert select(SPT, q, arr2, p, due) == 0
    # several rules may pick the same job — allowed
    arr3, p3, due3 = [0, 1], [1, 5], [2, 9]
    assert {select(r, [0, 1], arr3, p3, due3) for r in (FIFO, SPT, EDD)} == {0}


# ------------------------------------------------------------- trajectories
# J0 a=0 p=3 d=10 ; J1 a=1 p=2 d=4 ; J2 a=1 p=1 d=20 ; J3 a=2 p=4 d=7
STREAM = dict(arrival=[0, 1, 1, 2], processing=[3, 2, 1, 4], due=[10, 4, 20, 7])


@pytest.mark.parametrize("rule,start,comp,total_wait", [
    # SPT: J0 0-3, J2 3-4, J1 4-6, J3 6-10 ; waits 0,3,2,4
    (SPT, [0, 4, 3, 6], [3, 6, 4, 10], 9.0),
    # FIFO: J0 0-3, J1 3-5, J2 5-6, J3 6-10 ; waits 0,2,4,4
    (FIFO, [0, 3, 5, 6], [3, 5, 6, 10], 10.0),
    # EDD: J0 0-3, J1 3-5 (d4), J3 5-9 (d7), J2 9-10 ; waits 0,2,8,3
    (EDD, [0, 3, 9, 5], [3, 5, 10, 9], 13.0),
])
def test_hand_trajectory(rule, start, comp, total_wait):
    sim = run_policy(stream_from_lists(**STREAM), fixed(rule))
    jt = sim.job_table()
    np.testing.assert_allclose(jt["start_time"], start)
    np.testing.assert_allclose(jt["completion_time"], comp)
    m = episode_metrics(sim)
    assert m["total_wait"] == pytest.approx(total_wait)
    assert sim.wait_integral == pytest.approx(total_wait)
    assert sim.n_decisions == 2 and sim.n_auto == 2   # J0 and last job auto-started


def test_hand_metrics_edd():
    sim = run_policy(stream_from_lists(**STREAM), fixed(EDD))
    m = episode_metrics(sim)
    # completions 3,5,10,9 ; dues 10,4,20,7 -> tardiness 0,1,0,2 ; flows 3,4,9,7
    assert m["mean_tardiness"] == pytest.approx(3 / 4)
    assert m["miss_rate"] == pytest.approx(2 / 4)
    assert m["mean_flow"] == pytest.approx((3 + 4 + 9 + 7) / 4)
    assert m["mean_wait"] == pytest.approx(13 / 4)
    assert m["makespan"] == pytest.approx(10)


def test_simultaneous_completion_and_arrivals():
    # J0 a=0 p=2 ; J1 a=2 p=1 ; J2 a=2 p=0.5 -> at t=2 completion first, then both arrive, then decide
    js = stream_from_lists([0, 2, 2], [2, 1, 0.5], [9, 9, 9])
    sim = DispatchSim(js)
    assert sim.reset()
    assert sim.t == 2 and sim.queue == [1, 2] and sim.running == -1
    assert sim.completion[0] == 2
    sim.step(SPT)
    assert sim.start[2] == 2 and sim.start[1] == 2.5
    assert sim.wait_integral == pytest.approx(0.5)


def test_simultaneous_arrivals_to_idle_server():
    # two jobs arrive together at an idle server -> decision (not auto-start)
    js = stream_from_lists([3, 3], [2, 1], [10, 4])
    sim = DispatchSim(js)
    assert sim.reset() and sim.t == 3 and sim.queue == [0, 1]
    assert raw_features(sim)[FEATURE_NAMES.index("arr_rate")] == pytest.approx(2 / 3)


def test_no_start_before_arrival_and_idle_gap():
    js = stream_from_lists([0, 5], [1, 1], [3, 9])
    sim = run_policy(js, fixed(SPT))
    np.testing.assert_allclose(sim.job_table()["start_time"], [0, 5])
    assert sim.n_decisions == 0 and sim.wait_integral == 0


def test_arrivals_during_service_join_queue():
    # J0 runs 0-10; J1..J3 arrive during service; all waiting at t=10
    js = stream_from_lists([0, 1, 2, 3], [10, 3, 1, 2], [99, 99, 99, 99])
    sim = DispatchSim(js)
    assert sim.reset() and sim.t == 10 and sorted(sim.queue) == [1, 2, 3]


def test_trivial_decision_not_skipped_when_disabled():
    js = stream_from_lists([0, 5], [1, 1], [3, 9])
    sim = run_policy(js, fixed(SPT), skip_trivial=False)
    assert sim.n_decisions == 2


# ------------------------------------------------------ randomised invariants
NORMAL = dict(name="normal", T_arr=300, arrival_rate=0.8,
              processing=dict(kind="lognormal", mean=1.0, cv=1.0), due_k=[2, 6])
BURST = dict(NORMAL, name="burst", burst=dict(mult=3.0, dur=50))
BIMODAL = dict(NORMAL, name="bimodal",
               processing=dict(kind="bimodal", p_long=0.1, mean_short=0.5, mean_long=5.5, shape=4))


def check_invariants(sim):
    jt = sim.job_table()
    a, p, s, c = jt["arrival_time"], jt["processing_time"], jt["start_time"], jt["completion_time"]
    assert not np.isnan(s).any() and not np.isnan(c).any()       # every job completes
    assert sim.n_completed == sim.n                                # ... exactly once
    assert np.all(s >= a - 1e-12)                                  # never before arrival
    np.testing.assert_allclose(c, s + p)                           # non-preemptive
    order = np.argsort(s, kind="stable")
    assert len(np.unique(s[order])) == len(s) or np.all(p > 0)
    assert np.all(s[order][1:] >= c[order][:-1] - 1e-9)            # one job at a time
    # work conserving: after each completion, if a job was waiting it starts immediately
    for k in range(len(order) - 1):
        cur, nxt = order[k], order[k + 1]
        waiting = a[order[k + 1:]] <= c[cur] + 1e-12
        if waiting.any():
            assert s[nxt] == pytest.approx(c[cur])
        else:
            assert s[nxt] == pytest.approx(a[order[k + 1:]].min())
    wait = s - a
    assert sim.wait_integral == pytest.approx(wait.sum(), rel=1e-9, abs=1e-9)


@pytest.mark.parametrize("spec", [NORMAL, BURST, BIMODAL])
@pytest.mark.parametrize("rule", [FIFO, SPT, EDD, "random"])
def test_invariants_random_streams(spec, rule):
    rng = np.random.default_rng(0)
    for idx in range(5):
        js = make_stream(spec, NS_TEST, 0, idx)
        choose = (lambda sim: int(rng.integers(3))) if rule == "random" else fixed(rule)
        check_invariants(run_policy(js, choose))


def test_seed_reproducibility_and_separation():
    a = make_stream(NORMAL, NS_TRAIN, 0, 7)
    b = make_stream(NORMAL, NS_TRAIN, 0, 7)
    c = make_stream(NORMAL, NS_TEST, 0, 7)
    np.testing.assert_array_equal(a.arrival, b.arrival)
    np.testing.assert_array_equal(a.processing, b.processing)
    np.testing.assert_array_equal(a.due, b.due)
    assert a.n != c.n or not np.allclose(a.arrival, c.arrival)


def test_processing_shift_preserves_mean():
    for spec in (BIMODAL, dict(NORMAL, processing=dict(kind="lognormal", mean=1.0, cv=3.0))):
        ps = np.concatenate([make_stream(spec, NS_TEST, 1, i).processing for i in range(200)])
        assert ps.mean() == pytest.approx(1.0, rel=0.05)


def test_burst_increases_arrivals():
    nb = np.mean([make_stream(BURST, NS_TEST, 0, i).n for i in range(100)])
    nn = np.mean([make_stream(NORMAL, NS_TEST, 0, i).n for i in range(100)])
    # expected extra = 0.8*(3-1)*50 = 80
    assert nb - nn == pytest.approx(80, abs=12)
    assert nn == pytest.approx(240, abs=8)


# ------------------------------------------------------------------- env
def test_env_reward_identity_and_termination():
    C = 7.0
    env = DispatchEnv(StreamSampler(BURST, NS_TRAIN, 0, 0), reward_scale=C)
    rng = np.random.default_rng(1)
    for ep in range(3):
        obs, info = env.reset()
        pre = info["pre_decision_wait"]
        tot, term, trunc = 0.0, False, False
        while not (term or trunc):
            obs, r, term, trunc, _ = env.step(int(rng.integers(3)))
            assert r <= 0
            tot += r
        assert term and not trunc
        m = episode_metrics(env.sim)
        assert pre - C * tot == pytest.approx(m["total_wait"], rel=1e-9)


@pytest.mark.parametrize("regime", ["normal", "mixed"])
@pytest.mark.parametrize("policy", ["FIFO", "SPT", "EDD", "random"])
def test_return_identity_training_scale(regime, policy):
    """Post-hoc P3 (revision): with the training scale C=5 and the actual training specs,
    undiscounted return G = sum_k r_k = -(W_total - W_pre)/C, where W_pre (waiting accrued before the
    first agent decision) is action-independent. Also: W_pre > 0 occurs, so G != -W_total/C in general."""
    from dispatch import scenarios as S
    cfg = S.load()
    spec, scen = S.train_spec(cfg, regime)
    C = 5.0
    env = DispatchEnv(StreamSampler(spec, NS_TRAIN, scen, 0), reward_scale=C)
    rng = np.random.default_rng(3)
    n_pre_pos = 0
    for ep in range(6):
        _, info = env.reset()
        w_pre = info["pre_decision_wait"]
        n_pre_pos += w_pre > 0
        G, term, trunc = 0.0, False, False
        while not (term or trunc):
            a = int(rng.integers(3)) if policy == "random" else {"FIFO": 0, "SPT": 1, "EDD": 2}[policy]
            _, r, term, trunc, _ = env.step(a)
            G += r
        W = episode_metrics(env.sim)["total_wait"]
        assert G == pytest.approx(-(W - w_pre) / C, rel=1e-9, abs=1e-9)
        assert G <= 0
    assert n_pre_pos > 0


def test_env_checker():
    from gymnasium.utils.env_checker import check_env
    env = DispatchEnv(StreamSampler(NORMAL, NS_TRAIN, 0, 0))
    check_env(env, skip_render_check=True)


def test_normalizer_roundtrip(tmp_path):
    x = np.abs(np.random.default_rng(0).normal(size=(50, 20))) * 5
    nz = Normalizer.fit(x)
    nz.save(tmp_path / "n.json")
    nz2 = Normalizer.load(tmp_path / "n.json")
    np.testing.assert_allclose(nz(x), nz2(x))
    assert np.abs(nz(x)).max() <= 10
