"""Tune the parametrised v2 baselines on the COMMON validation set (ns=2; never on test streams).
  Tabular: one rule per queue-length bin (5 bins), coordinate descent from all-SPT, 3 sweeps
  AgingSPT: alpha grid
Objective: mean over validation streams of episode mean waiting (same as the learned selectors).
Output: configs/v2/baselines_tuned.json (frozen before test evaluation)."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import JobRule, Q_BINS, TabularSelector, run_job_rule  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.sim import run_policy  # noqa: E402

ALPHAS = [0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]


def score_tab(table, streams):
    pol = TabularSelector(table)
    return float(np.mean([episode_metrics(run_policy(js, pol))["mean_wait"] for js in streams]))


if __name__ == "__main__":
    out = ROOT / "configs" / "v2" / "baselines_tuned.json"
    if out.exists():
        raise SystemExit(f"{out} exists (frozen)")
    val = SV.validation_streams(SV.load(), "common")
    table = [1] * len(Q_BINS)
    best = score_tab(table, val)
    spt = best
    trace = [dict(table=list(table), score=best)]
    for sweep in range(3):
        changed = False
        for b in range(len(Q_BINS)):
            for r in (0, 1, 2):
                if r == table[b]:
                    continue
                cand = list(table)
                cand[b] = r
                s = score_tab(cand, val)
                trace.append(dict(table=cand, score=s))
                if s < best - 1e-12:
                    best, table, changed = s, cand, True
        if not changed:
            break
    ag = {al: float(np.mean([episode_metrics(run_job_rule(js, JobRule("aging", al)))["mean_wait"]
                             for js in val])) for al in ALPHAS}
    alpha = min(ag, key=ag.get)
    res = dict(validation="common ns=2 n=%d" % len(val), SPT_val=spt,
               Tabular=dict(table=table, bins_lower_edges=list(Q_BINS), val=best, rel_to_SPT=best / spt - 1,
                            n_evaluated=len(trace)),
               AgingSPT=dict(alpha=alpha, val=ag[alpha], grid={str(k): v for k, v in ag.items()}))
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
