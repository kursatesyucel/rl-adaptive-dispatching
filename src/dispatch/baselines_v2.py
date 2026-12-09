"""Revision v2 baselines (protocol v2, section 5).

Policies in the SAME action space as the learned selectors (choose FIFO/SPT/EDD at each decision):
  TabularSelector   rule per queue-length bin, tuned on validation (non-deep adaptive baseline)
  RolloutOracle     PRIVILEGED: knows the whole stream incl. true processing times; at each decision it
                    tries every distinct rule candidate, completes the episode with the base rule (SPT on
                    the scheduler's information) and keeps the best. One-step rollout = policy improvement
                    over SPT, so on every stream it is never worse than SPT. Upper reference, not deployable.
  exact_oracle      PRIVILEGED exhaustive search over all rule sequences (small instances only).
Job-level rules OUTSIDE the action space (extended baselines, reported separately):
  HRRN              highest response ratio (wait + p_hat)/p_hat
  AgingSPT          smallest p_hat - alpha * wait, alpha tuned on validation
All policies only read processing-time ESTIMATES (sim.p_obs) except the oracles' evaluation of outcomes.
"""
from __future__ import annotations

import numpy as np

from .sim import DispatchSim, SPT

Q_BINS = (2, 3, 5, 9, 17)  # lower edges of queue-length bins: 2, 3-4, 5-8, 9-16, 17+


def q_bin(q: int) -> int:
    return int(np.searchsorted(Q_BINS, q, side="right") - 1)


class TabularSelector:
    def __init__(self, table, name="Tabular"):
        self.table = list(table)
        self.name = name

    def __call__(self, sim: DispatchSim) -> int:
        return self.table[q_bin(len(sim.queue))]


def _finish(sim: DispatchSim, base=SPT) -> float:
    pending = not sim.done
    while pending:
        pending = sim.step(base)
    return sim.wait_integral


class RolloutOracle:
    name = "Oracle-Rollout"

    def __init__(self, base=SPT):
        self.base = base

    def __call__(self, sim: DispatchSim) -> int:
        cands = sim.candidates()
        best, best_v = self.base, np.inf
        seen = {}
        for r in (self.base,) + tuple(x for x in range(3) if x != self.base):   # base first: ties -> base
            j = cands[r]
            if j in seen:
                continue
            c = sim.clone()
            v = _finish(c, self.base) if c.step(r) else c.wait_integral
            seen[j] = v
            if v < best_v - 1e-12:
                best, best_v = r, v
        return best


def exact_oracle(stream, max_nodes=2_000_000):
    """Minimum total waiting over all rule sequences (distinct job choices only). Returns (W, nodes).

    Exact dynamic programming: at a decision epoch the server is idle and the future depends only on
    (t, set of queued jobs, index of the next arrival), so the optimal cost-to-go is memoised on that key.
    Equivalent to exhaustive enumeration (tests/test_v2_baselines.py) but far cheaper."""
    nodes = 0
    memo = {}

    def rec(sim):  # returns optimal additional waiting from this decision epoch
        nonlocal nodes
        key = (sim.t, frozenset(sim.queue), sim.next_arr)
        if key in memo:
            return memo[key]
        nodes += 1
        if nodes > max_nodes:
            raise RuntimeError("too many nodes")
        w0 = sim.wait_integral
        best = np.inf
        for j in dict.fromkeys(sim.candidates()):
            c = sim.clone()
            v = rec(c) + (c.wait_integral - w0) if c.step_job(j) else c.wait_integral - w0
            best = min(best, v)
        memo[key] = best
        return best

    sim = DispatchSim(stream)
    if not sim.reset():
        return sim.wait_integral, 1
    return sim.wait_integral + rec(sim), nodes


def exact_oracle_bruteforce(stream):
    """Plain enumeration (tests only)."""
    def rec(sim):
        best = np.inf
        for j in dict.fromkeys(sim.candidates()):
            c = sim.clone()
            best = min(best, rec(c) if c.step_job(j) else c.wait_integral)
        return best
    sim = DispatchSim(stream)
    return rec(sim) if sim.reset() else sim.wait_integral


class JobRule:
    """Job-level priority rule (outside the 3-rule action space); smallest key is started."""

    def __init__(self, kind: str, alpha: float = 0.0):
        self.kind, self.alpha = kind, alpha
        self.name = "HRRN" if kind == "hrrn" else f"AgingSPT({alpha:g})"

    def pick(self, sim: DispatchSim) -> int:
        t, p, a = sim.t, sim.p_obs, sim.arr
        if self.kind == "hrrn":
            return min(sim.queue, key=lambda j: (-(t - a[j] + p[j]) / max(p[j], 1e-12), a[j], j))
        return min(sim.queue, key=lambda j: (p[j] - self.alpha * (t - a[j]), a[j], j))


def run_job_rule(stream, rule: JobRule) -> DispatchSim:
    sim = DispatchSim(stream)
    pending = sim.reset()
    while pending:
        pending = sim.step_job(rule.pick(sim))
    return sim


def srpt_lower_bound(stream) -> float:
    """Lower bound on total waiting of ANY non-preemptive schedule (any policy, full information):
    preemptive SRPT minimises total flow time on one machine with release dates (Schrage 1968), and every
    non-preemptive schedule is a feasible preemptive one; waiting = flow - processing for both.
    Uses TRUE processing times."""
    import heapq
    a, p = stream.arrival, stream.processing
    n = len(a)
    t, i, heap, flow = 0.0, 0, [], 0.0
    while i < n or heap:
        if not heap:
            t = max(t, a[i])
        while i < n and a[i] <= t:
            heapq.heappush(heap, (p[i], i))
            i += 1
        rem, j = heapq.heappop(heap)
        nxt = a[i] if i < n else np.inf
        if t + rem <= nxt:
            t += rem
            flow += t - a[j]
        else:
            heapq.heappush(heap, (rem - (nxt - t), j))
            t = nxt
    return float(flow - p.sum())
