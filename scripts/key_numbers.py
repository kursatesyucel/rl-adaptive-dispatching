"""Collect the numbers cited in the paper from analysis/*.csv into analysis/key_numbers.json."""
import json
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]; AN = ROOT / "analysis"
T = pd.read_csv(AN / "table_all_metrics.csv"); D = pd.read_csv(AN / "table_diff_vs_spt.csv")
M = pd.read_csv(AN / "table_mixed_minus_normal.csv"); P = pd.read_csv(AN / "pvalues_holm.csv")
DF = pd.read_csv(AN / "table_diff_vs_spt_finalckpt.csv"); MF = pd.read_csv(AN / "table_mixed_minus_normal_finalckpt.csv")
L = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]
d = D[(D.metric == "mean_wait") & D.method.isin(L)]
out = {
 "rel_vs_spt_pct_range_best": [round(100 * d.rel_vs_SPT.min(), 3), round(100 * d.rel_vs_SPT.max(), 3)],
 "n_cells_learned_better_than_spt": int((d.rel_vs_SPT < 0).sum()), "n_cells": int(len(d)),
 "n_cells_ci_excludes_zero_worse": int((d.rel_lo > 0).sum()),
 "rel_vs_spt_pct_A": {r.method: [round(100*r.rel_vs_SPT,3), round(100*r.rel_lo,3), round(100*r.rel_hi,3)] for r in d[d.scenario=="A"].itertuples()},
 "rel_vs_spt_pct_by_scenario": {s: {r.method: round(100*r.rel_vs_SPT,3) for r in g.itertuples()} for s, g in d.groupby("scenario")},
 "oracle_rel_vs_spt_pct": {r.scenario: [round(100*r.rel_vs_SPT,3), round(100*r.rel_lo,3)] for r in D[(D.metric=="mean_wait")&(D.method=="Oracle-BestFixed")].itertuples()},
 "fixed_rel_vs_spt_pct": {f"{r.method}|{r.scenario}": round(100*r.rel_vs_SPT,1) for r in D[(D.metric=="mean_wait")&D.method.isin(["EDD","FIFO","RandomRule"])].itertuples()},
 "mixed_vs_normal_rel_pct": {f"{r.algo}|{r.scenario}": [round(100*r.rel,3), round(100*r.rel_lo,3), round(100*r.rel_hi,3)] for r in M[M.metric=="mean_wait"].itertuples()},
 "final_ckpt_rel_vs_spt_pct_range": [round(100*DF[(DF.metric=="mean_wait")&DF.method.isin(L)].rel_vs_SPT.min(),3), round(100*DF[(DF.metric=="mean_wait")&DF.method.isin(L)].rel_vs_SPT.max(),3)],
 "final_ckpt_mixed_vs_normal_rel_pct": {f"{r.algo}|{r.scenario}": [round(100*r.rel,3), round(100*r.rel_lo,3), round(100*r.rel_hi,3)] for r in MF[MF.metric=="mean_wait"].itertuples()},
 "pvalues_holm_lt_005": int((P.p_holm < 0.05).sum()), "n_tests": int(len(P)),
}
mw = T[T.metric=="mean_wait"].pivot(index="scenario", columns="method", values="mean")
p95 = T[T.metric=="p95_wait"].pivot(index="scenario", columns="method", values="mean")
out["mean_wait"] = mw.round(3).to_dict(orient="index"); out["p95_wait"] = p95.round(3).to_dict(orient="index")
for met in ["miss_rate", "mean_tardiness", "mean_flow"]:
    out[met] = T[T.metric==met].pivot(index="scenario", columns="method", values="mean").round(3).to_dict(orient="index")
R = pd.read_csv(AN / "table_rule_shares.csv"); a = R[R.q_bin=="all"].groupby("config")[["n","n_distinguishing"]].sum()
out["frac_distinguishing"] = (a.n_distinguishing/a.n).round(3).to_dict()
r = R[R.q_bin!="all"]; g = r.assign(w=r.share_distinguishing.fillna(0)*r.n_distinguishing).groupby(["config","rule"])[["w","n_distinguishing"]].sum()
out["rule_share_distinguishing"] = (g.w/g.n_distinguishing).round(3).unstack().to_dict(orient="index")
C = pd.read_csv(AN / "table_training_cost.csv")
out["training_cost"] = C.groupby(["algo","regime"])[["steps","episodes","jobs","wall_s","train_s_excl_eval","best_step"]].mean().round(0).reset_index().to_dict(orient="records")
out["inference_us"] = pd.read_csv(AN / "table_inference_us.csv").set_index("method").us_per_decision.round(1).to_dict()
ps = pd.read_csv(AN / "table_per_seed_mean_wait.csv"); out["per_seed_B-out"] = {f"{r.method}|s{r.seed}": r._5 for r in ps[["method","seed","B-out"]].itertuples()} if False else ps[["method","seed","B-out"]].round(3).values.tolist()
(AN / "key_numbers.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ["rel_vs_spt_pct_range_best","n_cells_learned_better_than_spt","n_cells_ci_excludes_zero_worse","n_cells","oracle_rel_vs_spt_pct","final_ckpt_rel_vs_spt_pct_range","pvalues_holm_lt_005","n_tests","frac_distinguishing","rule_share_distinguishing","rel_vs_spt_pct_A"]}, indent=0))
print({k:v for k,v in out["mixed_vs_normal_rel_pct"].items()})
print('FINAL', out["final_ckpt_mixed_vs_normal_rel_pct"])

# LaTeX tables: scripts/tex_tables.py
