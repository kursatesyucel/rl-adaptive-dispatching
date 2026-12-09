"""Per-episode metrics computed over ALL jobs (protocol section 9)."""
from __future__ import annotations

import numpy as np


def episode_metrics(sim) -> dict:
    jt = sim.job_table()
    a, s, c, d = jt["arrival_time"], jt["start_time"], jt["completion_time"], jt["due_date"]
    if sim.n == 0:
        raise ValueError("empty stream")
    if np.isnan(c).any():
        raise ValueError("episode not complete: some jobs unfinished")
    wait = s - a
    flow = c - a
    tard = np.maximum(0.0, c - d)
    miss = (c > d).astype(float)
    makespan = float(c.max())
    return {
        "n_jobs": int(sim.n),
        "n_decisions": int(sim.n_decisions),
        "n_auto": int(sim.n_auto),
        "mean_wait": float(wait.mean()),
        "total_wait": float(wait.sum()),
        "p95_wait": float(np.percentile(wait, 95)),
        "max_wait": float(wait.max()),
        "mean_flow": float(flow.mean()),
        "miss_rate": float(miss.mean()),
        "mean_tardiness": float(tard.mean()),
        "makespan": makespan,
        "utilization": float(jt["processing_time"].sum() / makespan),
        "max_queue": int(sim.max_queue),
        "wait_integral": float(sim.wait_integral),
    }
