"""Evaluate a policy on a list of job streams; collects metrics and decision logs."""
from __future__ import annotations

import time

import numpy as np

from .metrics import episode_metrics
from .sim import DispatchSim


def evaluate(policy, streams, scen_id: int = 0, log_decisions: bool = False):
    rows, logs = [], []
    for idx, js in enumerate(streams):
        policy.reset(idx, scen_id)
        sim = DispatchSim(js)
        pending = sim.reset()
        counts = [0, 0, 0]
        t_inf = 0.0
        while pending:
            t0 = time.perf_counter()
            a = policy.act(sim)
            t_inf += time.perf_counter() - t0
            counts[a] += 1
            if log_decisions:
                cands = sim.candidates()
                logs.append((idx, sim.t, len(sim.queue), len(set(cands)), a))
            pending = sim.step(a)
        if sim.truncated:
            raise RuntimeError("truncated episode in evaluation")
        m = episode_metrics(sim)
        m.update(stream_idx=idx, n_fifo=counts[0], n_spt=counts[1], n_edd=counts[2],
                 infer_s_per_decision=(t_inf / max(1, sim.n_decisions)))
        m.update({f"meta_{k}": v for k, v in js.meta.items() if isinstance(v, (int, float, str))})
        rows.append(m)
    dl = np.asarray(logs, dtype=np.float64) if log_decisions else None
    return rows, dl
