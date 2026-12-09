"""Post-hoc analyses P1, P2 + revision tables (protocol/POSTHOC_v1.1.md). Reads recorded files only.

  python scripts/posthoc_analysis.py   -> analysis/posthoc/*.csv|.tex|.json
Requires: results/posthoc/commonval_*.csv (scripts/posthoc_common_val.py all),
          results/raw/test_ctrlg1_*.csv (scripts/eval_test.py --run results/runs/ctrlg1_* --ckpt best|final)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch.stats import rel  # noqa: E402

RAW, PH = ROOT / "results" / "raw", ROOT / "results" / "posthoc"
OUT = ROOT / "analysis" / "posthoc"
OUT.mkdir(parents=True, exist_ok=True)
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
LAB_M = {"A": "ID", "L-lo": "OOD", "L-hi": "OOD", "B-in": "ID", "B-out": "OOD", "C-in": "ID", "C-tail": "OOD",
         "C-bimodal": "OOD", "D-in": "OOD-combo", "D-out": "OOD"}
B = 10_000


def test_vec(mid, scen, metric="mean_wait"):
    d = pd.read_csv(RAW / f"test_{mid}.csv")
    return d[d.scenario == scen].sort_values("stream_idx")[metric].to_numpy()


def mat(mids, scen, metric="mean_wait"):
    return np.vstack([test_vec(m, scen, metric) for m in mids])


def f2(pt, lo, hi):
    return f"{100*pt:.2f} [{100*lo:.2f}, {100*hi:.2f}]"


spt = {sc: test_vec("SPT", sc)[None, :] for sc in MAIN}
summary = {}

# ------------------------------------------------------------------ P1 common validation
cv = pd.concat([pd.read_csv(f) for f in sorted(PH.glob("commonval_*.csv"))], ignore_index=True)
g = cv.groupby(["run_id", "ckpt", "val_set"]).mean_wait.mean().unstack()
s_spt = g.loc[("SPT", "fixed")]
g = g.drop(index=("SPT", "fixed"))
g["score"] = 0.5 * (g["normal"] / s_spt["normal"] + g["mixed"] / s_spt["mixed"])
g = g.reset_index()
sel = []
for rid, h in g.groupby("run_id"):
    h = h.set_index("ckpt")
    choice = "best" if h.loc["best", "score"] <= h.loc["final", "score"] else "final"
    sel.append(dict(run_id=rid, score_best=h.loc["best", "score"], score_final=h.loc["final", "score"],
                    chosen=choice))
sel = pd.DataFrame(sel)
sel.to_csv(OUT / "commonval_selection.csv", index=False)
g.to_csv(OUT / "commonval_scores.csv", index=False)
summary["commonval_SPT"] = s_spt.to_dict()
summary["commonval_n_final_chosen"] = int((sel.chosen == "final").sum())
summary["commonval_chosen"] = dict(zip(sel.run_id, sel.chosen))

cfgs = {f"{a.upper()}-{r.capitalize()}": [f"main_{a}_{r}_s{s}_" + sel.set_index("run_id").loc[f"main_{a}_{r}_s{s}", "chosen"]
                                          for s in range(5)] for a in ("dqn", "ppo") for r in ("normal", "mixed")}
rows = []
for sc in MAIN:
    M = {k: mat(v, sc) for k, v in cfgs.items()}
    r = dict(scenario=sc, label_mixed=LAB_M[sc])
    for k in M:
        r[f"{k}_vsSPT"] = rel(M[k], spt[sc], B=B, seed=2)[:3]
    for a in ("DQN", "PPO"):
        r[f"{a}_MminusN"] = rel(M[f"{a}-Mixed"], M[f"{a}-Normal"], B=B, seed=3)[:3]
    rows.append(r)
P1 = pd.DataFrame(rows)
P1.to_csv(OUT / "commonval_results.csv", index=False)
vs = np.array([[P1[f"{k}_vsSPT"][i][0] for k in cfgs] for i in range(len(P1))])
lo = np.array([[P1[f"{k}_vsSPT"][i][1] for k in cfgs] for i in range(len(P1))])
summary["commonval_rel_vs_spt_pct_range"] = [round(100 * vs.min(), 3), round(100 * vs.max(), 3)]
summary["commonval_n_cells_better_than_spt"] = int((vs < 0).sum())
summary["commonval_n_cells_ci_excl_zero_worse"] = int((lo > 0).sum())
mm = {f"{a}|{r.scenario}": [round(100 * x, 3) for x in r[f"{a}_MminusN"]] for _, r in P1.iterrows() for a in ("DQN", "PPO")}
summary["commonval_mixed_vs_normal_pct"] = mm
summary["commonval_mixed_vs_normal_n_ci_excl_zero"] = int(sum((v[1] > 0) or (v[2] < 0) for v in mm.values()))
with open(OUT / "table_commonval_mixed_vs_normal.tex", "w") as fh:
    fh.write("\\begin{tabular}{llrr}\n\\toprule\n Scenario & Label (M) & DQN & PPO \\\\\n\\midrule\n")
    for _, r in P1.iterrows():
        fh.write(f"{r.scenario} & {r.label_mixed} & {f2(*r['DQN_MminusN'])} & {f2(*r['PPO_MminusN'])} \\\\\n")
    fh.write("\\bottomrule\n\\end{tabular}\n")

# ------------------------------------------------------------------ P2 gamma = 1 control
ctrl_files = sorted(RAW.glob("test_ctrlg1_*_best.csv"))
if ctrl_files:
    runs = {}
    for a in ("dqn", "ppo"):
        rj = [json.loads((ROOT / "results/runs" / f"ctrlg1_{a}_normal_s{s}" / "run.json").read_text()) for s in range(5)]
        runs[a] = rj
        summary[f"ctrlg1_{a}_status"] = [r["status"] for r in rj]
        summary[f"ctrlg1_{a}_gamma"] = sorted({r["hyperparameters"]["gamma"] for r in rj})
        summary[f"ctrlg1_{a}_best_val"] = [round(r["best_val_mean_wait"], 4) for r in rj]
        summary[f"ctrlg1_{a}_best_step"] = [r["best_step"] for r in rj]
        m = [json.loads((ROOT / "results/runs" / f"main_{a}_normal_s{s}" / "run.json").read_text()) for s in range(5)]
        summary[f"main_{a}_normal_best_val"] = [round(r["best_val_mean_wait"], 4) for r in m]
    spt_val = json.loads((ROOT / "configs/selected_hp.json").read_text())["_meta"]["spt_val"]["normal"]
    summary["spt_val_normal"] = spt_val
    rows = []
    for a in ("dqn", "ppo"):
        for ck in ("best", "final"):
            for sc in MAIN:
                G1 = mat([f"ctrlg1_{a}_normal_s{s}_{ck}" for s in range(5)], sc)
                G9 = mat([f"main_{a}_normal_s{s}_{ck}" for s in range(5)], sc)
                rows.append(dict(algo=a.upper(), ckpt=ck, scenario=sc,
                                 g1_vs_spt=rel(G1, spt[sc], B=B, seed=2)[:3],
                                 g1_vs_g09=rel(G1, G9, B=B, seed=3)[:3]))
    P2 = pd.DataFrame(rows)
    P2.to_csv(OUT / "ctrlg1_results.csv", index=False)
    for ck in ("best", "final"):
        q = P2[P2.ckpt == ck]
        v = np.array([x[0] for x in q.g1_vs_spt]); l = np.array([x[1] for x in q.g1_vs_spt])
        summary[f"ctrlg1_{ck}_rel_vs_spt_pct_range"] = [round(100 * v.min(), 3), round(100 * v.max(), 3)]
        summary[f"ctrlg1_{ck}_n_better_than_spt"] = int((v < 0).sum())
        summary[f"ctrlg1_{ck}_n_ci_excl_zero_worse"] = int((l > 0).sum())
        for a in ("DQN", "PPO"):
            qq = q[q.algo == a]
            summary[f"ctrlg1_{ck}_{a}_vs_g09_pct"] = {r.scenario: [round(100 * x, 3) for x in r.g1_vs_g09] for r in qq.itertuples()}
            summary[f"ctrlg1_{ck}_{a}_vs_spt_pct"] = {r.scenario: [round(100 * x, 3) for x in r.g1_vs_spt] for r in qq.itertuples()}
    with open(OUT / "table_ctrlg1.tex", "w") as fh:
        fh.write("\\begin{tabular}{lllll}\n\\toprule\n & \\multicolumn{2}{c}{$\\gamma=1$ vs SPT} & "
                 "\\multicolumn{2}{c}{$\\gamma=1$ vs $\\gamma=0.9$} \\\\\nScenario & DQN-N & PPO-N & DQN-N & PPO-N \\\\\n\\midrule\n")
        q = P2[P2.ckpt == "best"]
        for sc in MAIN:
            d = q[(q.scenario == sc) & (q.algo == "DQN")].iloc[0]; p = q[(q.scenario == sc) & (q.algo == "PPO")].iloc[0]
            fh.write(f"{sc} & {f2(*d.g1_vs_spt)} & {f2(*p.g1_vs_spt)} & {f2(*d.g1_vs_g09)} & {f2(*p.g1_vs_g09)} \\\\\n")
        fh.write("\\bottomrule\n\\end{tabular}\n")

# ------------------------------------------------------------------ HP search table (gamma report)
s = pd.read_csv(ROOT / "results" / "hpsearch_summary.csv")
r = pd.read_csv(ROOT / "results" / "hpsearch_runs.csv")
per = r.groupby(["algo", "cand", "regime"]).ratio.mean().unstack()
with open(OUT / "table_hp_search.tex", "w") as fh:
    fh.write("\\begin{tabular}{llrrrr}\n\\toprule\nAlgorithm & setting & $\\gamma$ & score & Normal & Mixed \\\\\n\\midrule\n")
    for x in s.itertuples():
        hp = json.loads(x.hp)
        setting = f"lr {hp['learning_rate']:g}" if x.algo == "dqn" else f"ent {hp['ent_coef']}"
        mark = " *" if (x.algo, x.cand) in (("dqn", "hp3"), ("ppo", "hp3")) else ""
        fh.write(f"{x.algo.upper()} & {setting} & {hp['gamma']} & {100*(x.score-1):.2f}{mark} & "
                 f"{100*(per.loc[(x.algo, x.cand), 'normal']-1):.2f} & {100*(per.loc[(x.algo, x.cand), 'mixed']-1):.2f} \\\\\n")
    fh.write("\\bottomrule\n\\end{tabular}\n")

# ------------------------------------------------------------------ tail table (item 7)
T = pd.read_csv(ROOT / "analysis" / "audit" / "tail_metrics_all_methods.csv")
order = ["SPT", "EDD", "FIFO", "DQN-N", "DQN-M", "PPO-N", "PPO-M"]
with open(OUT / "table_tail.tex", "w") as fh:
    fh.write("\\begin{tabular}{l" + "r" * len(order) + "}\n\\toprule\n & " + " & ".join(order) + " \\\\\n\\midrule\n")
    for sc in ("B-out", "D-out", "L-hi"):
        for met, nm in (("mean_wait", "mean"), ("p95_wait", "p95"), ("max_wait", "max")):
            vals = [T[(T.scenario == sc) & (T.method == m) & (T.metric == met)].value.iloc[0] for m in order]
            fh.write(f"{sc} {nm} & " + " & ".join(f"{v:.1f}" for v in vals) + " \\\\\n")
    fh.write("\\bottomrule\n\\end{tabular}\n")

(OUT / "posthoc_numbers.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
