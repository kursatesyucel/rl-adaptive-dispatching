"""LaTeX tables generated from analysis/*.csv (run after analyze.py)."""
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
AN = ROOT / "analysis"
BS = "\\"
RE = BS + BS  # TeX row end
L = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]
ORDER = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]

T = pd.read_csv(AN / "table_all_metrics.csv")
D = pd.read_csv(AN / "table_diff_vs_spt.csv")
M = pd.read_csv(AN / "table_mixed_minus_normal.csv")
MF = pd.read_csv(AN / "table_mixed_minus_normal_finalckpt.csv")
d = D[(D.metric == "mean_wait") & D.method.isin(L)]
mw = T[T.metric == "mean_wait"].pivot(index="scenario", columns="method", values="mean")
p95 = T[T.metric == "p95_wait"].pivot(index="scenario", columns="method", values="mean")
lab = {k: v["label"] for k, v in yaml.safe_load(open(ROOT / "configs" / "scenarios.yaml"))["test"].items()}


def ci(p, lo, hi, nd=2):
    return f"{p:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


def wrap(colspec, header, body):
    return "\n".join([BS + "begin{tabular}{" + colspec + "}", BS + "toprule", *header, BS + "midrule",
                      *body, BS + "bottomrule", BS + "end{tabular}"]) + "\n"


# Table: learned vs SPT
hdr = ["Scenario & Label (N/M) & SPT & DQN-N & DQN-M & PPO-N & PPO-M " + RE,
       " & & mean wait & " + BS + "multicolumn{4}{c}{mean wait relative to SPT, " + BS + "% [95" + BS + "% CI]} " + RE]
body = []
for s in ORDER:
    cells = [ci(*(100 * d[(d.scenario == s) & (d.method == m)].iloc[0][["rel_vs_SPT", "rel_lo", "rel_hi"]]))
             for m in L]
    body.append(f"{s} & {lab[s][0]}/{lab[s][1]} & {mw.loc[s, 'SPT']:.3f} & " + " & ".join(cells) + " " + RE)
(AN / "table_rel_vs_spt.tex").write_text(wrap("llrrrrr", hdr, body))

# Table: Mixed vs Normal
mm, mf = M[M.metric == "mean_wait"], MF[MF.metric == "mean_wait"]
hdr = [" & & " + BS + "multicolumn{2}{c}{best-validation checkpoint} & " + BS +
       "multicolumn{2}{c}{final checkpoint} " + RE,
       "Scenario & Label (M) & DQN & PPO & DQN & PPO " + RE]
body = []
for s in ORDER:
    c = [ci(*(100 * tab[(tab.scenario == s) & (tab.algo == a)].iloc[0][["rel", "rel_lo", "rel_hi"]]))
         for tab in (mm, mf) for a in ("DQN", "PPO")]
    body.append(f"{s} & {lab[s][1]} & " + " & ".join(c) + " " + RE)
(AN / "table_mixed_vs_normal.tex").write_text(wrap("llrrrr", hdr, body))

# Table: fixed rules
fx = ["SPT", "EDD", "FIFO", "RandomRule"]
hdr = ["Scenario & " + BS + "multicolumn{4}{c}{mean wait} & " + BS + "multicolumn{4}{c}{95th-percentile wait} " + RE,
       " & " + " & ".join(fx + fx) + " " + RE]
body = [s + " & " + " & ".join(f"{mw.loc[s, m]:.2f}" for m in fx) + " & " +
        " & ".join(f"{p95.loc[s, m]:.1f}" for m in fx) + " " + RE for s in ORDER]
(AN / "table_fixed_rules.tex").write_text(wrap("l" + "r" * 8, hdr, body))
print("tex tables written")
