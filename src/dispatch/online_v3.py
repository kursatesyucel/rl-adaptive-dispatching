"""Revision v3 non-clairvoyant online selectors (protocol v3, section 5). All choose among {FIFO, SPT, EDD} and read
only information available at the decision time (queue, past arrivals, processing-time information p_obs, due
dates). Training-time feedback may use the simulator (like RL returns); the deployed policies do not."""
from __future__ import annotations

import numpy as np

from .features import Normalizer, raw_features
from .sim import DispatchSim, EDD, FIFO, SPT

INF = float("inf")


class ThresholdSelector:
    """B1: SPT unless a FIFO/EDD candidate has waited >= tw longer than the SPT job, is at most tp longer
    (processing-time information), and the queue has at most tq jobs."""

    def __init__(self, tw=INF, tp=0.0, tq=INF):
        self.tw, self.tp, self.tq = tw, tp, tq
        self.name = "TS" if tw < INF else "TS(=SPT)"

    def __call__(self, sim: DispatchSim) -> int:
        if self.tw == INF or len(sim.queue) > self.tq:
            return SPT
        c = sim.candidates()
        S = c[SPT]
        a, p = sim.arr, sim.p_obs
        best, best_w = None, -INF
        for r in (FIFO, EDD):
            j = c[r]
            if j == S:
                continue
            if (a[S] - a[j]) >= self.tw and (p[j] - p[S]) <= self.tp and (sim.t - a[j]) > best_w:
                best, best_w = r, sim.t - a[j]
        return SPT if best is None else best


def context(sim: DispatchSim, norm: Normalizer) -> np.ndarray:
    return np.append(norm(raw_features(sim)), 1.0)


def spt_continuation_cost(sim: DispatchSim, job: int) -> float:
    """Additional total waiting from this decision epoch if `job` is started now and SPT (on p_obs) is used
    afterwards. Uses the simulator's future (training-time feedback / diagnostic labels only)."""
    c = sim.clone()
    w0 = c.wait_integral
    pend = c.step_job(job)
    while pend:
        pend = c.step(SPT)
    return c.wait_integral - w0


class LinearBandit:
    """B2: per-action ridge regression of the SPT-continuation cost on the context."""

    def __init__(self, dim, lam=1.0):
        self.A = np.stack([lam * np.eye(dim) for _ in range(3)])
        self.b = np.zeros((3, dim))
        self.beta = np.zeros((3, dim))

    def update(self, x, y, actions):
        for r in actions:
            self.A[r] += np.outer(x, x)
            self.b[r] += x * y

    def refit(self):
        for r in range(3):
            self.beta[r] = np.linalg.solve(self.A[r], self.b[r])

    def predict(self, x):
        return self.beta @ x


class BanditSelector:
    """Deployed CB: deviate from SPT only if the predicted saving exceeds delta."""

    def __init__(self, beta, norm: Normalizer, delta=0.0, name="CB"):
        self.beta, self.norm, self.delta, self.name = np.asarray(beta), norm, delta, name

    def __call__(self, sim):
        c = sim.candidates()
        if len(set(c)) == 1:
            return SPT
        q = self.beta @ context(sim, self.norm)
        r = int(np.argmin(q))
        return r if (c[r] != c[SPT] and q[SPT] - q[r] > self.delta) else SPT


class ClassifierSelector:
    """Deployed IL: deviate to the most probable non-SPT class only if its probability >= tau."""

    def __init__(self, model, norm: Normalizer, tau=0.5, name="IL"):
        self.model, self.norm, self.tau, self.name = model, norm, tau, name
        self.classes = list(model.classes_)

    def __call__(self, sim):
        c = sim.candidates()
        if len(set(c)) == 1:
            return SPT
        pr = self.model.predict_proba(self.norm(raw_features(sim))[None, :])[0]
        best_r, best_p = SPT, -1.0
        for k, r in enumerate(self.classes):
            if r != SPT and c[r] != c[SPT] and pr[k] > best_p:
                best_r, best_p = r, pr[k]
        return best_r if best_p >= self.tau else SPT


def oracle_label(sim: DispatchSim):
    """Rule whose job Oracle-Rollout chooses (SPT preferred on ties; FIFO before EDD for the same job) and the
    rollout cost of every distinct candidate. Same decision rule as baselines_v2.RolloutOracle."""
    c = sim.candidates()
    costs = {}
    best, best_v = SPT, INF
    for r in (SPT, FIFO, EDD):
        j = c[r]
        if j not in costs:
            costs[j] = spt_continuation_cost(sim, j)
        if costs[j] < best_v - 1e-12:
            best, best_v = r, costs[j]
    return best, {r: costs[c[r]] for r in (FIFO, SPT, EDD)}
