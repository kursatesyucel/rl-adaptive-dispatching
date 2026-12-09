"""v3 audit: check the oracle/bound inequalities on the stored v2 raw results (no recomputation).
For every v2 evaluation set and stream: W_LB(SRPT) <= W_exact <= min(W_rollout, W_SPT, W_FIFO, W_EDD) on
solved streams, W_rollout <= W_SPT on all streams, W_LB <= every policy. Output: analysis/v3/check_v2_inequalities.csv"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results_v2" / "raw"
OUT = ROOT / "analysis" / "v3"
OUT.mkdir(parents=True, exist_ok=True)
TOL = 1e-9

def tw(m):
    d = pd.read_csv(RAW / f"test_{m}.csv", usecols=["scenario", "stream_idx", "total_wait"])
    return d.rename(columns={"total_wait": f"W_{m}"})

h = pd.concat([pd.read_csv(f) for f in sorted((RAW / "headroom").glob("*.csv"))])
d = h
for m in ("SPT", "FIFO", "EDD", "Oracle-Rollout", "HRRN"):
    d = d.merge(tw(m), on=["scenario", "stream_idx"], how="left")
rows = []
for sc, g in d.groupby("scenario", sort=False):
    s = g[g.exact_solved]
    rel = lambda a, b: (a - b) / b.abs().clip(lower=1e-12)
    rows.append(dict(
        scenario=sc, n=len(g), n_solved=int(g.exact_solved.sum()),
        spt_match_headroom=bool((rel(g.W_SPT, g.W_spt).abs() < 1e-9).all()) if g["W_SPT"].notna().all() else None,
        viol_exact_gt_spt=int((s.W_exact > s.W_spt * (1 + TOL)).sum()),
        viol_exact_gt_rollout=int((s.W_exact > s["W_Oracle-Rollout"] * (1 + TOL)).sum()) if s["W_Oracle-Rollout"].notna().all() else None,
        viol_exact_gt_fifo=int((s.W_exact > s.W_FIFO * (1 + TOL)).sum()) if s["W_FIFO"].notna().all() else None,
        viol_exact_gt_edd=int((s.W_exact > s.W_EDD * (1 + TOL)).sum()) if s["W_EDD"].notna().all() else None,
        viol_rollout_gt_spt=int((g["W_Oracle-Rollout"] > g.W_spt * (1 + TOL)).sum()) if g["W_Oracle-Rollout"].notna().all() else None,
        viol_lb_gt_exact=int((s.W_lb_srpt > s.W_exact * (1 + TOL)).sum()),
        viol_lb_gt_hrrn=int((g.W_lb_srpt > g.W_HRRN * (1 + TOL)).sum()) if g["W_HRRN"].notna().all() else None,
        n_wspt_zero=int((g.W_spt <= 0).sum()),
        min_n_decisions=int(g.n_decisions.min())))
r = pd.DataFrame(rows)
r.to_csv(OUT / "check_v2_inequalities.csv", index=False)
print(r.to_string())
