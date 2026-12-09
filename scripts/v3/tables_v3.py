"""LaTeX tables for revision v3, generated from analysis/v3 CSV files (no typed numbers).
Outputs in analysis/v3: tab_v3_online.tex, tab_v3_shu.tex, tab_v3_eqsens.tex, tab_v3_il.tex"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AN = ROOT / "analysis" / "v3"
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
f2 = lambda v: "--" if pd.isna(v) else f"{v:.2f}"  # noqa: E731


def online():
    T = pd.read_csv(AN / "v3test_rel_spt.csv")
    C = pd.read_csv(AN / "v3test_common_states.csv").set_index("group")
    order = [("DQN-Normal", "same, learned (RL)"), ("DQN-Mixed", "same, learned (RL)"),
             ("PPO-Normal", "same, learned (RL)"), ("PPO-Mixed", "same, learned (RL)"),
             ("TS", "same, threshold"), ("CB-Normal", "same, bandit"), ("CB-Mixed", "same, bandit"),
             ("CB-ext-Normal", "same, bandit (Am.~1)"), ("CB-ext-Mixed", "same, bandit (Am.~1)"),
             ("IL-LogReg", "same, imitation"), ("IL-Tree", "same, imitation"), ("IL-HGB", "same, imitation"),
             ("IL-MLP", "same, imitation"), ("HRRN", "expanded"), ("Oracle-Rollout", "same, clairvoyant")]
    lines = [r"\begin{tabular}{llrrrrr}\toprule",
             r"Method & Action space & \multicolumn{2}{c}{vs SPT, all streams (\%)} & Capture & Dev. & Prec.\\",
             r" & & range & cells $>0$ & max & (\%) & (\%)\\\midrule"]
    for m, space in order:
        a = T[(T.population == "all") & (T.method == m)]
        if a.empty:
            continue
        s = T[(T.population == "solved") & (T.method == m) & (T.n_streams >= 50)]
        dev = prec = "--"
        if m in C.index:
            dev, prec = f"{100 * C.loc[m, 'dev_rate']:.2f}", f"{100 * C.loc[m, 'precision']:.1f}"
        lines.append(f"{m} & {space} & {a.rel_to_spt.min():.2f} to {a.rel_to_spt.max():.2f} & "
                     f"{int((a.lo > 0).sum())}/{len(a)} & {s.capture.max():.3f} & {dev} & {prec}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (AN / "tab_v3_online.tex").write_text("\n".join(lines) + "\n")


def shu():
    D = pd.read_csv(AN / "a2_solved_vs_unsolved.csv")
    D = D[D.scenario.isin(MAIN)]
    lines = [r"\begin{tabular}{llrrrrrrr}\toprule",
             r"Scenario & Group & $n$ & jobs & decisions & mean $Q$ & max $Q$ & load & SPT wait\\\midrule"]
    for _, r in D.iterrows():
        lines.append(f"{r.scenario} & {r.group} & {r.n} & {r.n_jobs:.0f} & {r.n_decisions:.0f} & {r.mean_queue:.2f} & "
                     f"{r.max_queue:.1f} & {r.realised_load:.2f} & {r.spt_mean_wait:.2f}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (AN / "tab_v3_shu.tex").write_text("\n".join(lines) + "\n")


def eqsens():
    T = pd.read_csv(AN / "a4_equivalence_sensitivity.csv")
    lines = [r"\begin{tabular}{lrrrr}\toprule",
             r"Margin & DQN equiv. & DQN inconcl. & PPO equiv. & PPO inconcl.\\\midrule"]
    for M, g in T.groupby("margin"):
        c = g.groupby(["algo", "decision"]).size()
        get = lambda a, d: int(c.get((a, d), 0))  # noqa: E731
        lines.append(f"$\\pm{M:.2f}\\%$ & {get('DQN', 'equivalent')} & {get('DQN', 'inconclusive')} & "
                     f"{get('PPO', 'equivalent')} & {get('PPO', 'inconclusive')}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (AN / "tab_v3_eqsens.tex").write_text("\n".join(lines) + "\n")


def il():
    V = pd.read_csv(ROOT / "results_v3" / "partb" / "il_classification_val.csv")
    sel = json.loads((ROOT / "configs" / "v3" / "selected.json").read_text())["IL"]
    lines = [r"\begin{tabular}{lrrrrrr}\toprule",
             r"Model & Precision & Recall & F1 & Bal.\ acc. & PR-AUC & $\tau$\\\midrule"]
    for _, r in V.iterrows():
        tau = f"{sel[r.model]['tau']:.2f}" if r.model in sel else "--"
        lines.append(f"{r.model} & {r.precision:.3f} & {r.recall:.3f} & {r.f1:.3f} & {r.balanced_acc:.3f} & "
                     f"{r.pr_auc:.3f} & {tau}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (AN / "tab_v3_il.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    shu()
    eqsens()
    il()
    online()
    print("ok")
