"""Revision v3: verification utilities for the clairvoyant references (protocol v3, section 3).

Nothing here changes the v2 oracles in baselines_v2.py; these functions re-implement or extend them so that
the v2 values can be checked independently.

Definitions (same stream, same objective = total waiting W = sum_i (s_i - a_i)):
  * rule-switching action space R(x): at each decision epoch the distinct jobs selected by FIFO, SPT, EDD,
    where the rules read the scheduler's processing-time information p_obs (estimates under noise).
  * exact oracle: min over all action sequences in R of W, knowing future arrivals and true service times.
    For any policy pi whose decisions lie in R (every learned selector, every fixed rule, Oracle-Rollout)
    W_exact <= W_pi on the same stream (pathwise), because pi's realised sequence is one feasible sequence.
  * Oracle-Rollout: one-step look-ahead with SPT continuation. W_rollout <= W_SPT (policy-improvement
    argument, see MATHEMATICAL_VERIFICATION.md), but there is NO general order between W_rollout and the
    optimal non-clairvoyant policy: it is an achievable clairvoyant reference, not a bound.
  * SRPT: preemptive relaxation; W_SRPT = sum_i (C_i - a_i - p_i) <= W of every non-preemptive schedule.
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import replace

import numpy as np

from .sim import DispatchSim, SPT, FIFO, EDD


def _key(sim: DispatchSim):
    # At a decision epoch the server is idle, so the future depends only on the current time, the set of
    # waiting jobs and the next arrival index (all job attributes are static). Exact float time: states are
    # merged only if bit-identical, so no approximation is introduced.
    return (sim.t, frozenset(sim.queue), sim.next_arr)


class Budget(RuntimeError):
    pass


def exact_oracle_policy(stream, max_nodes=100_000, sim_factory=DispatchSim):
    """Exact DP over rule sequences. Returns (W_opt, nodes, policy) where policy maps a decision-state key
    to an optimal job. Raises Budget if more than max_nodes distinct states are needed."""
    memo, pol = {}, {}
    nodes = 0

    def rec(sim):
        nonlocal nodes
        k = _key(sim)
        if k in memo:
            return memo[k]
        nodes += 1
        if nodes > max_nodes:
            raise Budget(nodes)
        w0 = sim.wait_integral
        best, best_j = np.inf, None
        for j in dict.fromkeys(sim.candidates()):     # distinct jobs only; duplicate rule choices merged
            c = sim.clone()
            pend = c.step_job(j)                          # advance first, then read the accrued waiting
            v = (c.wait_integral - w0) + (rec(c) if pend else 0.0)
            if v < best:
                best, best_j = v, j
        memo[k], pol[k] = best, best_j
        return best

    sim = sim_factory(stream)
    if not sim.reset():                                  # zero decision epochs: W is policy-independent
        return sim.wait_integral, 0, pol
    return sim.wait_integral + rec(sim), nodes, pol


def replay(stream, pol, sim_factory=DispatchSim) -> DispatchSim:
    """Execute the DP policy in a fresh simulator (independent check of the DP value)."""
    sim = sim_factory(stream)
    pending = sim.reset()
    while pending:
        pending = sim.step_job(pol[_key(sim)])
    return sim


def action_values(sim: DispatchSim, mode="rollout", max_nodes=100_000):
    """Cost-to-go (additional total waiting from this decision epoch to the end) of every distinct
    candidate job. mode='rollout': candidate, then SPT (on p_obs) to the end; mode='exact': candidate, then
    the optimal rule sequence. Returns {job: (value, [rules choosing it])}."""
    w0 = sim.wait_integral
    cands = sim.candidates()
    out = {}
    for j in dict.fromkeys(cands):
        c = sim.clone()
        pend = c.step_job(j)
        if mode == "rollout":
            while pend:
                pend = c.step(SPT)
            v = c.wait_integral - w0
        else:
            v = c.wait_integral - w0
            if pend:
                sub = c.clone()
                sub_w0 = sub.wait_integral
                Wsub, _, _ = _exact_from(sub, max_nodes)
                v += Wsub - sub_w0
        out[j] = (v, [r for r in (FIFO, SPT, EDD) if cands[r] == j])
    return out


def _exact_from(sim, max_nodes):
    """Exact optimum starting at a pending decision epoch of an existing simulator."""
    memo = {}
    nodes = 0

    def rec(s):
        nonlocal nodes
        k = _key(s)
        if k in memo:
            return memo[k]
        nodes += 1
        if nodes > max_nodes:
            raise Budget(nodes)
        w0 = s.wait_integral
        best = np.inf
        for j in dict.fromkeys(s.candidates()):
            c = s.clone()
            pend = c.step_job(j)
            v = (c.wait_integral - w0) + (rec(c) if pend else 0.0)
            best = min(best, v)
        memo[k] = best
        return best

    return sim.wait_integral + rec(sim), nodes, None


def true_information(stream):
    """Same stream with the scheduler given the TRUE processing times (privileged diagnostic). Due dates are
    unchanged (they were set from the estimates), so only the rules' and features' p changes."""
    return replace(stream, p_est=None)


# ---------------------------------------------------------------------------------------------------------
# SRPT preemptive relaxation, written independently of baselines_v2.srpt_lower_bound
def srpt_schedule(arrival, processing):
    """Preemptive SRPT on one machine. Returns completion times C (array). Ties: smaller remaining time,
    then smaller index. Preemption happens only at arrivals (the only events at which the order can
    change)."""
    a = np.asarray(arrival, float)
    p = np.asarray(processing, float)
    n = len(a)
    order = np.argsort(a, kind="stable")
    C = np.full(n, np.nan)
    t, k, heap = 0.0, 0, []
    while k < n or heap:
        if not heap:
            t = max(t, a[order[k]])
        while k < n and a[order[k]] <= t:
            i = order[k]
            heapq.heappush(heap, (p[i], i))
            k += 1
        rem, i = heapq.heappop(heap)
        nxt = a[order[k]] if k < n else np.inf
        if t + rem <= nxt:
            t += rem
            C[i] = t
        else:
            heapq.heappush(heap, (rem - (nxt - t), i))
            t = nxt
    return C


def srpt_total_waiting(arrival, processing):
    """W_LB = sum_i (C_i^SRPT - a_i - p_i): in a preemptive schedule a job also waits after its first
    start whenever it is preempted, so waiting = flow time - processing time."""
    C = srpt_schedule(arrival, processing)
    return float(np.sum(C - np.asarray(arrival) - np.asarray(processing)))


def nonpreemptive_optimum_bruteforce(arrival, processing):
    """Minimum total waiting over ALL non-preemptive schedules (any job order, idle time allowed), by
    enumerating job orders; for a fixed order, starting every job as early as possible is optimal.
    Exponential: tests only (n <= 8)."""
    a = np.asarray(arrival, float)
    p = np.asarray(processing, float)
    best = np.inf
    for perm in itertools.permutations(range(len(a))):
        t, w = 0.0, 0.0
        for i in perm:
            s = max(t, a[i])
            w += s - a[i]
            t = s + p[i]
        best = min(best, w)
    return best
