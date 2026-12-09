"""Protocol v3 A7 analysis (post-hoc, descriptive; association only). Input: results_v3/raw/deviation.
Outputs: analysis/v3/a7_*.csv, a7_numbers.json, figures/v3/fig_v3_deviation.{pdf,png}.
Counterfactual values are SPT-continuation (rollout) costs unless stated; they are approximate action values,
not exact advantages (exact values only on S-hi)."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "results_v3" / "raw" / "deviation"
OUT = ROOT / "analysis" / "v3"
FIG = ROOT / "figures" / "v3"
FIG.mkdir(parents=True, exist_ok=True)
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
QB = [2, 3, 5, 9, 17, 10**9]
QL = ["2", "3-4", "5-8", "9-16", "17+"]


def load(traj):
    tabs, choices, runs = [], [], None
    for sc in MAIN:
        z = np.load(DEV / f"{traj}_{sc}.npz", allow_pickle=True)
        t = pd.DataFrame(z["table"])
        X = z["X"]
        st = t[t.k >= 0].reset_index(drop=True)
        assert len(st) == len(X)
        st["fifo_is_spt"] = (X[:, 11] == X[:, 14]) & (X[:, 12] == X[:, 15])
        st["edd_is_spt"] = (X[:, 17] == X[:, 14]) & (X[:, 18] == X[:, 15])
        st["arr_rate"] = X[:, 10]
        tabs.append((st, t[t.k < 0]))
        choices.append(z["choices"])
        runs = list(z["runs"])
    S = pd.concat([a for a, _ in tabs], ignore_index=True)
    T = pd.concat([b for _, b in tabs], ignore_index=True)
    return S, T, np.concatenate(choices, axis=1), runs


def job_of(rule, st):
    """Map a rule index to a canonical job id within the state: 1 = SPT's job, 0 = FIFO's, 2 = EDD's."""
    r = np.asarray(rule)
    j = r.copy()
    j[(r == 0) & st.fifo_is_spt.values] = 1
    j[(r == 2) & st.edd_is_spt.values] = 1
    j[(r == 2) & ~st.edd_is_spt.values & (st.same_fe.values == 1)] = 0
    return j


def cost_of(rule, st):
    r = np.asarray(rule)
    return np.choose(r, [st.cost_fifo.values, st.cost_spt.values, st.cost_edd.values])


def main():
    nums = {}
    # ---------------- oracle trajectories
    S, T, _, _ = load("oracle")
    tel = T.assign(err=lambda d: (d.adv - (d.cost_spt - d.cost_fifo)).abs())
    nums["telescoping_max_abs_err"] = float(tel.err.max())
    S["qbin"] = pd.cut(S.q_len, QB, right=False, labels=QL)
    by_sc = S.groupby("scenario").agg(states=("deviates", "size"), dev_rate=("deviates", "mean"),
                                      to_fifo=("oracle", lambda x: (x == 0).mean()),
                                      to_edd=("oracle", lambda x: (x == 2).mean())).reindex(MAIN)
    by_sc.to_csv(OUT / "a7_oracle_deviation_by_scenario.csv")
    by_q = S.groupby("qbin", observed=False).agg(states=("deviates", "size"), dev_rate=("deviates", "mean"))
    by_q.to_csv(OUT / "a7_oracle_deviation_by_queue.csv")
    S["pvq"] = pd.qcut(S.p_var, 5, labels=False, duplicates="drop")
    by_pv = S.groupby("pvq").agg(p_var_median=("p_var", "median"), dev_rate=("deviates", "mean"))
    by_pv.to_csv(OUT / "a7_oracle_deviation_by_pvar.csv")
    feats = ["q_len", "p_var", "dp12", "wait_max", "arr_rate", "burst"]
    comp = S.groupby("deviates")[feats].median().T
    comp.columns = ["SPT chosen (median)", "deviation (median)"]
    comp.to_csv(OUT / "a7_oracle_deviation_characteristics.csv")
    dv = S[S.deviates == 1].sort_values("adv", ascending=False)
    tot = dv.adv.sum()
    share_top10 = dv.adv.head(max(1, len(dv) // 10)).sum() / tot
    nums.update(oracle_states=int(len(S)), oracle_dev_rate=float(S.deviates.mean()), oracle_deviations=int(len(dv)),
                adv_median=float(dv.adv.median()), adv_mean=float(dv.adv.mean()),
                improvement_share_top10pct_deviations=float(share_top10),
                deviations_per_stream_mean=float(len(dv) / T.shape[0]))
    # ---------------- common states (SPT trajectories): oracle labels vs learned selectors
    C, _, ch, runs = load("spt")
    jo = job_of(C.oracle.values, C)
    odev = jo != 1
    rows = []
    groups = {}
    for i, r in enumerate(runs):
        cfg = "DQN" if "_dqn_" in r else "PPO"
        cfg += "-Normal" if "_normal_" in r else "-Mixed"
        groups.setdefault(cfg, []).append(i)
    for cfg, idx in groups.items():
        for i in idx:
            jm = job_of(ch[i], C)
            mdev = jm != 1
            hit = mdev & (jm == jo)
            adv = C.cost_spt.values - cost_of(ch[i], C)
            rows.append(dict(config=cfg, run=runs[i], dev_rate=mdev.mean(),
                             precision=hit.sum() / max(1, mdev.sum()), recall=hit.sum() / max(1, odev.sum()),
                             mean_adv_at_own_dev=adv[mdev].mean() if mdev.any() else np.nan))
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "a7_common_state_learned_runs.csv", index=False)
    Rg = R.groupby("config")[["dev_rate", "precision", "recall", "mean_adv_at_own_dev"]].mean()
    Rg.loc["Oracle-Rollout"] = [odev.mean(), 1.0, 1.0, (C.cost_spt.values - cost_of(C.oracle.values, C))[odev].mean()]
    nums.update(common_states=int(len(C)), common_oracle_dev_rate=float(odev.mean()))
    Rg.to_csv(OUT / "a7_common_state_summary.csv")
    # counterfactual cost of a non-SPT choice by queue length (tests the v2 "short queues cost little" statement)
    C["qbin"] = pd.cut(C.q_len, QB, right=False, labels=QL)
    cf = []
    for q, g in C.groupby("qbin", observed=False):
        for rule, col, same in (("FIFO", "cost_fifo", "fifo_is_spt"), ("EDD", "cost_edd", "edd_is_spt")):
            gg = g[~g[same]]
            cf.append(dict(qbin=q, rule=rule, states=len(gg), mean_extra_cost=(gg[col] - gg.cost_spt).mean(),
                           median_extra_cost=(gg[col] - gg.cost_spt).median(),
                           frac_beneficial=((gg[col] - gg.cost_spt) < -1e-12).mean()))
    CF = pd.DataFrame(cf)
    CF.to_csv(OUT / "a7_counterfactual_by_queue.csv", index=False)
    # ---------------- S-hi exact vs rollout action values
    E = pd.read_csv(DEV / "shi_exact.csv")
    nums.update(shi_states=int(len(E)), shi_exact_dev_rate=float(E.exact_dev.mean()),
                shi_rollout_dev_rate=float(E.rollout_dev.mean()), shi_agree=float(E.agree.mean()),
                shi_corr_adv=float(np.corrcoef(E.exact_adv, E.rollout_adv)[0, 1]),
                shi_exact_dev_given_rollout_dev=float(E[E.rollout_dev == 1].exact_dev.mean()) if E.rollout_dev.any() else None,
                shi_rollout_dev_given_exact_dev=float(E[E.exact_dev == 1].rollout_dev.mean()) if E.exact_dev.any() else None)
    (OUT / "a7_numbers.json").write_text(json.dumps(nums, indent=1))
    # ---------------- figure
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.3))
    ax[0].bar(QL, 100 * by_q.dev_rate.values, color="#4C72B0")
    for k, (q, n) in enumerate(zip(QL, by_q.states.values)):
        ax[0].text(k, 100 * by_q.dev_rate.values[k], f"n={n}", ha="center", va="bottom", fontsize=7)
    ax[0].set_xlabel("queue length at decision")
    ax[0].set_ylabel("Oracle-Rollout deviation rate (%)")
    for rule, c in (("FIFO", "#888"), ("EDD", "#C44E52")):
        g = CF[CF.rule == rule]
        ax[1].plot(QL, g.mean_extra_cost.values, "o-", color=c, label=f"{rule} instead of SPT")
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_xlabel("queue length at decision")
    ax[1].set_ylabel("mean extra waiting (rollout, time units)")
    ax[1].legend(frameon=False, fontsize=8)
    x = np.arange(len(Rg))
    ax[2].bar(x - 0.2, 100 * Rg.dev_rate.values, 0.4, label="deviation rate", color="#4C72B0")
    ax[2].bar(x + 0.2, 100 * Rg.precision.values, 0.4, label="precision vs oracle", color="#DD8452")
    ax[2].set_xticks(x)
    ax[2].set_xticklabels(Rg.index, rotation=30, ha="right", fontsize=8)
    ax[2].set_ylabel("%")
    ax[2].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v3_deviation.{ext}", dpi=200)
    print(json.dumps(nums, indent=1))
    print(by_sc.round(4).to_string())
    print(by_q.round(4).to_string())
    print(comp.round(3).to_string())
    print(Rg.round(4).to_string())
    print(CF.round(3).to_string())


if __name__ == "__main__":
    main()
