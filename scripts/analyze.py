"""Phase 6: all tables and figures from recorded raw data (results/raw, results/runs).

  python scripts/analyze.py            # writes analysis/*.csv, analysis/*.tex, figures/*.pdf|png
Every number in the paper must come from a file written here.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.stats import boot_mean, diff, rel, signflip_p, holm  # noqa: E402

import os  # noqa: E402
RAW = Path(os.environ.get("DISPATCH_RAW", ROOT / "results" / "raw"))
AN = Path(os.environ.get("DISPATCH_AN", ROOT / "analysis"))
FIG = Path(os.environ.get("DISPATCH_FIG", ROOT / "figures"))
RUNS_GLOB_PREFIX = os.environ.get("DISPATCH_RUNPREFIX", "main")
AN.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)
B = 10_000

# --- style (validated palette slots; see dataviz skill) ---------------------------
INK, INK2, MUTED, GRID = "#1f1f1e", "#52514e", "#898781", "#e1e0d9"
ALGO_COL = {"DQN": "#2a78d6", "PPO": "#eb6834"}
RULE_COL = {"FIFO": "#1baf7a", "SPT": "#eda100", "EDD": "#6250d6"}
FIXED_STYLE = {"SPT": (INK, "s"), "EDD": (INK2, "D"), "FIFO": (MUTED, "^"), "RandomRule": (MUTED, "x"),
               "Oracle-BestFixed": (INK, "*")}
plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.bbox": "tight", "figure.dpi": 150})
LEARNED = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]
FIXED = ["FIFO", "SPT", "EDD", "RandomRule"]
METRICS = ["mean_wait", "p95_wait", "mean_flow", "miss_rate", "mean_tardiness"]
# One scenario order for every table and figure (same as the paper's tables).
MAIN_ORDER = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]


def main_scenarios(sets):
    main = [k for k, v in sets.items() if v["family"] == "main"]
    assert sorted(main) == sorted(MAIN_ORDER), main
    return list(MAIN_ORDER)


def lstyle(m):
    algo, reg = m.split("-")
    return dict(color=ALGO_COL[algo], marker="o", mfc=ALGO_COL[algo] if reg == "Mixed" else "white",
                mec=ALGO_COL[algo])


def load(ckpt="best"):
    dfs = []
    for f in sorted(RAW.glob("test_*.csv")):
        mid = f.stem[5:]
        if mid.startswith(RUNS_GLOB_PREFIX + "_") and not mid.endswith(f"_{ckpt}"):
            continue
        if not (mid.startswith(RUNS_GLOB_PREFIX + "_") or mid in FIXED or mid.startswith("RandomRule_s0")):
            continue
        d = pd.read_csv(f)
        meta = json.loads(f.with_suffix(".json").read_text())
        d["seed"] = meta.get("seed", -1)
        if mid.startswith("RandomRule"):
            d["method"] = "RandomRule"
        dfs.append(d)
    return pd.concat(dfs, ignore_index=True)


def matrices(df, scen, metric):
    """{method: array(S, n)} with streams aligned by stream_idx; adds Oracle-BestFixed."""
    d = df[df.scenario == scen]
    out = {}
    for m, g in d.groupby("method"):
        p = g.pivot_table(index="seed", columns="stream_idx", values=metric)
        out[m] = p.sort_index(axis=1).to_numpy()
    if all(r in out for r in ("FIFO", "SPT", "EDD")):
        mw = {r: d[d.method == r].sort_values("stream_idx") for r in ("FIFO", "SPT", "EDD")}
        W = np.vstack([mw[r]["mean_wait"].to_numpy() for r in ("FIFO", "SPT", "EDD")])
        best = W.argmin(0)  # chosen in hindsight by MEAN WAIT (diagnostic only)
        M = np.vstack([mw[r][metric].to_numpy() for r in ("FIFO", "SPT", "EDD")])
        out["Oracle-BestFixed"] = M[best, np.arange(M.shape[1])][None, :]
    return out


def fmt(pt, lo, hi, nd=3):
    return f"{pt:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


def main_tables(df, sets, tag=""):
    main = main_scenarios(sets)
    rows, drows, mrows = [], [], []
    pvals = {}
    for sc in main:
        lab = sets[sc]["label"]
        for metric in METRICS:
            mats = matrices(df, sc, metric)
            for m, W in mats.items():
                pt, lo, hi, _ = boot_mean([W], B=B, seed=1)
                rows.append(dict(scenario=sc, metric=metric, method=m, mean=pt, lo=lo, hi=hi,
                                 n_seeds=W.shape[0], n_streams=W.shape[1]))
            if metric != "mean_wait" and metric != "p95_wait":
                continue
            for m in LEARNED + ["EDD", "FIFO", "RandomRule", "Oracle-BestFixed"]:
                if m not in mats:
                    continue
                pt, lo, hi, _ = diff(mats[m], mats["SPT"], B=B, seed=2)
                rp, rlo, rhi, _ = rel(mats[m], mats["SPT"], B=B, seed=2)
                drows.append(dict(scenario=sc, metric=metric, method=m, diff_vs_SPT=pt, lo=lo, hi=hi,
                                  rel_vs_SPT=rp, rel_lo=rlo, rel_hi=rhi))
                if metric == "mean_wait" and m in LEARNED:
                    pvals[f"{m}|{sc}|vsSPT"] = signflip_p(mats[m], mats["SPT"])
            for algo in ("DQN", "PPO"):
                a, b = mats.get(f"{algo}-Mixed"), mats.get(f"{algo}-Normal")
                if a is None or b is None:
                    continue
                pt, lo, hi, _ = diff(a, b, B=B, seed=3)
                rp, rlo, rhi, _ = rel(a, b, B=B, seed=3)
                mrows.append(dict(scenario=sc, metric=metric, algo=algo, mixed_minus_normal=pt, lo=lo,
                                  hi=hi, rel=rp, rel_lo=rlo, rel_hi=rhi,
                                  label_normal=lab[0], label_mixed=lab[1]))
                if metric == "mean_wait":
                    pvals[f"{algo}|{sc}|MixedVsNormal"] = signflip_p(a, b)
    adj = holm(pvals)
    pv = pd.DataFrame([dict(test=k, p=pvals[k], p_holm=adj[k]) for k in pvals])
    T = pd.DataFrame(rows)
    D = pd.DataFrame(drows)
    M = pd.DataFrame(mrows)
    T.to_csv(AN / f"table_all_metrics{tag}.csv", index=False)
    D.to_csv(AN / f"table_diff_vs_spt{tag}.csv", index=False)
    M.to_csv(AN / f"table_mixed_minus_normal{tag}.csv", index=False)
    pv.to_csv(AN / f"pvalues_holm{tag}.csv", index=False)
    return T, D, M, pv


def per_seed_table(df, sets):
    main = main_scenarios(sets)
    d = df[df.scenario.isin(main) & df.method.isin(LEARNED)]
    t = d.groupby(["method", "seed", "scenario"])["mean_wait"].mean().unstack("scenario")[main]
    t.to_csv(AN / "table_per_seed_mean_wait.csv")
    return t


def latex_main(T, D, sets):
    main = main_scenarios(sets)
    meth = FIXED + LEARNED + ["Oracle-BestFixed"]
    t = T[T.metric == "mean_wait"].pivot(index="scenario", columns="method", values="mean").loc[main, meth]
    lines = ["\\begin{tabular}{l" + "r" * len(meth) + "}", "\\toprule",
             "Scenario & " + " & ".join(meth) + " \\\\", "\\midrule"]
    for sc in main:
        lines.append(sc + " & " + " & ".join(f"{t.loc[sc, m]:.2f}" for m in meth) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    (AN / "table_mean_wait.tex").write_text("\n".join(lines))


# ------------------------------------------------------------------- figures
def fig_by_scenario(T, sets, metric, fname, xlabel):
    main = main_scenarios(sets)
    meth = ["Oracle-BestFixed", "SPT", "EDD", "FIFO", "RandomRule"] + LEARNED
    fig, axes = plt.subplots(2, 5, figsize=(10, 4.2), sharey=True)
    for ax, sc in zip(axes.flat, main):
        d = T[(T.metric == metric) & (T.scenario == sc)].set_index("method")
        for i, m in enumerate(meth):
            if m not in d.index:
                continue
            r = d.loc[m]
            if m in LEARNED:
                st = lstyle(m)
                ax.errorbar(r["mean"], i, xerr=[[r["mean"] - r.lo], [r.hi - r["mean"]]], fmt="none",
                            ecolor=st["color"], lw=1.2)
                ax.plot(r["mean"], i, ls="none", ms=5, **st)
            else:
                c, mk = FIXED_STYLE[m]
                ax.errorbar(r["mean"], i, xerr=[[r["mean"] - r.lo], [r.hi - r["mean"]]], fmt="none", ecolor=c, lw=1)
                ax.plot(r["mean"], i, ls="none", marker=mk, color=c, ms=5, mfc=c if mk != "x" else None)
        ax.set_title(f"{sc}", fontsize=10, color=INK)
        ax.set_yticks(range(len(meth)))
        ax.set_yticklabels(meth)
        ax.invert_yaxis()
        ax.set_xlabel(xlabel)
    fig.suptitle(f"{xlabel} by test scenario (95% CI; learned: seeds x streams; hollow = Normal-trained, "
                 "filled = Mixed-trained)", fontsize=9, color=INK2)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{fname}.{ext}")
    plt.close(fig)


def fig_rel_vs_spt(D, sets):
    """Learned configs: mean wait relative to SPT (%) per scenario, 95% CI (RQ1/RQ2)."""
    main = main_scenarios(sets)
    d = D[D.metric == "mean_wait"]
    fig, ax = plt.subplots(figsize=(7.5, 2.8))
    for k, m in enumerate(LEARNED + ["Oracle-BestFixed"]):
        g = d[d.method == m].set_index("scenario").reindex(main)
        x = np.arange(len(main)) + (k - 2) * 0.15
        y, lo, hi = 100 * g.rel_vs_SPT, 100 * g.rel_lo, 100 * g.rel_hi
        if m in LEARNED:
            st = lstyle(m)
            ax.errorbar(x, y, yerr=[y - lo, hi - y], fmt="none", ecolor=st["color"], lw=1.1)
            ax.plot(x, y, ls="none", ms=4.5, label=m, **st)
        else:
            ax.plot(x, y, ls="none", marker="*", color=INK, ms=6, label="Oracle-BestFixed (hindsight)")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(range(len(main)))
    ax.set_xticklabels(main, fontsize=8.5)
    ax.set_ylabel("mean wait vs SPT (%)\n(> 0: worse than SPT)")
    ax.legend(fontsize=8.5, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.2))
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_rel_vs_spt.{ext}")
    plt.close(fig)


def fig_mixed_minus_normal(M, sets):
    main = main_scenarios(sets)
    d = M[M.metric == "mean_wait"]
    fig, ax = plt.subplots(figsize=(7, 2.8))
    for k, algo in enumerate(("DQN", "PPO")):
        g = d[d.algo == algo].set_index("scenario").loc[main]
        x = np.arange(len(main)) + (k - 0.5) * 0.25
        y, lo, hi = 100 * g.rel, 100 * g.rel_lo, 100 * g.rel_hi
        ax.errorbar(x, y, yerr=[y - lo, hi - y], fmt="o", color=ALGO_COL[algo], ms=5, lw=1.2, label=algo)
    ax.axhline(0, color=INK2, lw=0.8)
    labs = [f"{sc}\n{sets[sc]['label'][1]}" for sc in main]
    ax.set_xticks(range(len(main)))
    ax.set_xticklabels(labs, fontsize=8.5)
    ax.set_ylabel("Mixed vs Normal mean wait (%)\n(< 0: mixed training better)")
    ax.set_xlabel("test scenario (2nd line: label for Mixed-trained models; all OOD for Normal-trained except A)",
                  fontsize=8.5)
    ax.legend(loc="upper left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_mixed_minus_normal.{ext}")
    plt.close(fig)


def fig_sweeps(df, sets):
    fams = [("burst_mult", "burst multiplier m (D=40)"), ("cv", "processing-time CV (mean 1, ρ=0.8)"),
            ("rho", "offered load ρ")]
    rows = []
    fig, axes = plt.subplots(1, 3, figsize=(10, 2.9), sharey=False)
    for ax, (fam, xl) in zip(axes, fams):
        pts = [(k, v["value"]) for k, v in sets.items() if v["family"] == fam]
        for m in LEARNED + ["Oracle-BestFixed", "EDD"]:
            xs, ys, los, his = [], [], [], []
            for sc, val in pts:
                mats = matrices(df, sc, "mean_wait")
                if m not in mats:
                    continue
                pt, lo, hi, _ = rel(mats[m], mats["SPT"], B=2000, seed=4)
                xs.append(val); ys.append(100 * pt); los.append(100 * lo); his.append(100 * hi)
                rows.append(dict(family=fam, value=val, method=m, rel_vs_SPT=pt, lo=lo, hi=hi))
            if not xs:
                continue
            if m in LEARNED:
                st = lstyle(m)
                ax.plot(xs, ys, lw=1.5, ms=4, label=m, **st)
                ax.fill_between(xs, los, his, color=st["color"], alpha=0.12, lw=0)
            elif m == "Oracle-BestFixed":
                ax.plot(xs, ys, color=INK, marker="*", lw=1, ms=5, label=m)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xlabel(xl)
        ax.set_ylabel("mean wait vs SPT (%)")
    axes[0].legend(fontsize=8.5)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_severity_sweeps.{ext}")
    plt.close(fig)
    pd.DataFrame(rows).to_csv(AN / "table_sweeps_rel_vs_spt.csv", index=False)


def fig_training_curves():
    sel = json.loads((ROOT / "configs" / "selected_hp.json").read_text())
    spt = sel["_meta"]["spt_val"]
    fig, axes = plt.subplots(1, 2, figsize=(8, 2.8), sharey=True)
    rows = []
    for ax, reg in zip(axes, ("normal", "mixed")):
        for algo in ("dqn", "ppo"):
            curves = []
            for rd in sorted((ROOT / "results" / "runs").glob(f"{RUNS_GLOB_PREFIX}_{algo}_{reg}_s*")):
                r = json.loads((rd / "run.json").read_text())
                if r["status"] != "completed":
                    continue
                c = json.loads((rd / "val_curve.json").read_text())
                curves.append([x["val_mean_wait"] / spt[reg] - 1 for x in c])
                steps = [x["step"] for x in c]
            if not curves:
                continue
            A = 100 * np.asarray(curves)
            col = ALGO_COL[algo.upper()]
            ax.plot(steps, A.mean(0), color=col, lw=1.5, label=f"{algo.upper()} (mean of {len(A)} seeds)")
            ax.fill_between(steps, A.min(0), A.max(0), color=col, alpha=0.15, lw=0)
            for s, v in zip(steps, A.T):
                rows.append(dict(regime=reg, algo=algo, step=s, mean=v.mean(), min=v.min(), max=v.max()))
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(f"trained and validated on {reg} workload", fontsize=10, color=INK)
        ax.set_xlabel("decision steps")
    axes[0].set_ylabel("validation mean wait vs SPT (%)")
    axes[0].legend(fontsize=8.5)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_training_curves.{ext}")
    plt.close(fig)
    pd.DataFrame(rows).to_csv(AN / "table_training_curves.csv", index=False)


def fig_rule_shares(sets):
    bins = [(2, 3), (4, 6), (7, 12), (13, 10**9)]
    blab = ["2–3", "4–6", "7–12", "≥13"]
    rows = []
    for f in sorted(RAW.glob(f"decisions_{RUNS_GLOB_PREFIX}_*_best.npz")):
        z = np.load(f)
        L = z["log"]
        meta = json.loads((RAW / f"test_{f.stem[10:]}.json").read_text())
        cfg = meta["method"]
        # columns: scen_idx, stream_idx, t, q_len, n_distinct, action, burst_active
        q, nd, act, bur = L[:, 3], L[:, 4], L[:, 5], L[:, 6]
        for burst in (0, 1):
            for (lo, hi), bl in zip(bins, blab):
                sel = (q >= lo) & (q <= hi) & (bur == burst)
                dist = sel & (nd >= 2)
                for a, rn in enumerate(("FIFO", "SPT", "EDD")):
                    rows.append(dict(config=cfg, seed=meta["seed"], burst_active=burst, q_bin=bl, rule=rn,
                                     n=int(sel.sum()), n_distinguishing=int(dist.sum()),
                                     share_all=float((act[sel] == a).mean()) if sel.any() else np.nan,
                                     share_distinguishing=float((act[dist] == a).mean()) if dist.any() else np.nan))
        # overall fraction of decisions where >=2 rules pick different jobs
        rows.append(dict(config=cfg, seed=meta["seed"], burst_active=-1, q_bin="all", rule="-",
                         n=int(len(L)), n_distinguishing=int((nd >= 2).sum()),
                         share_all=np.nan, share_distinguishing=np.nan))
    R = pd.DataFrame(rows)
    R.to_csv(AN / "table_rule_shares.csv", index=False)
    if R.empty:
        return
    G = R.groupby(["config", "burst_active", "q_bin", "rule"])["share_distinguishing"].mean().reset_index()
    # number of distinguishing decisions behind each bar (pooled over seeds), shown above the bar
    N = (R[R.rule == "SPT"].groupby(["config", "burst_active", "q_bin"])["n_distinguishing"].sum())
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.3), sharey=True)
    for ax, cfg in zip(axes, LEARNED):
        g = G[G.config == cfg]
        x = 0
        ticks, tl = [], []
        for burst in (0, 1):
            for bl in blab:
                bottom = 0
                for rn in ("SPT", "EDD", "FIFO"):
                    v = g[(g.burst_active == burst) & (g.q_bin == bl) & (g.rule == rn)]["share_distinguishing"]
                    v = float(v.iloc[0]) if len(v) and not np.isnan(v.iloc[0]) else 0
                    ax.bar(x, v, bottom=bottom, color=RULE_COL[rn], width=0.8, edgecolor="#fcfcfb", lw=1,
                           label=rn if (x == 0) else None)
                    bottom += v
                n = int(N.get((cfg, burst, bl), 0))
                ax.text(x, 1.02, f"{n / 1000:.0f}k" if n >= 1000 else str(n), ha="center", va="bottom",
                        fontsize=6.5, color=INK2, rotation=90)
                ticks.append(x); tl.append(bl)
                x += 1
            x += 0.6
        ax.set_xticks(ticks)
        ax.set_xticklabels(tl, fontsize=8, rotation=45)
        ax.text(1.5, -0.36, "no burst", ha="center", fontsize=8.5, color=INK2, transform=ax.get_xaxis_transform())
        ax.text(6.1, -0.36, "burst active", ha="center", fontsize=8.5, color=INK2, transform=ax.get_xaxis_transform())
        ax.set_title(cfg, fontsize=10, color=INK, pad=22)
    axes[0].set_ylabel("share of distinguishing decisions")
    axes[0].set_ylim(0, 1.18)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, fontsize=8.5, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_rule_shares.{ext}")
    plt.close(fig)


def cost_table():
    rows = []
    for rd in sorted((ROOT / "results" / "runs").glob(f"{RUNS_GLOB_PREFIX}_*")):
        r = json.loads((rd / "run.json").read_text())
        rows.append(dict(run_id=r["run_id"], algo=r["algo"], regime=r["regime"], seed=r["seed"],
                         status=r["status"], steps=r.get("decision_steps"), episodes=r.get("episodes"),
                         jobs=r.get("jobs_processed"), wall_s=r.get("wall_seconds"),
                         train_s_excl_eval=r.get("train_seconds_excl_eval"), best_step=r.get("best_step"),
                         decisions_by_component=json.dumps(r.get("decisions_by_component"))))
    C = pd.DataFrame(rows)
    C.to_csv(AN / "table_training_cost.csv", index=False)
    return C


def inference_table(df):
    d = df[df.family == "main"].groupby("method")["infer_s_per_decision"].mean() * 1e6
    d.rename("us_per_decision").to_csv(AN / "table_inference_us.csv")


if __name__ == "__main__":
    sets = S.test_sets(S.load())
    df = load("best")
    T, D, M, pv = main_tables(df, sets)
    per_seed_table(df, sets)
    latex_main(T, D, sets)
    fig_by_scenario(T, sets, "mean_wait", "fig_mean_wait_by_scenario", "mean waiting time")
    fig_by_scenario(T, sets, "p95_wait", "fig_p95_wait_by_scenario", "95th-percentile waiting time")
    fig_mixed_minus_normal(M, sets)
    fig_rel_vs_spt(D, sets)
    fig_sweeps(df, sets)
    fig_training_curves()
    fig_rule_shares(sets)
    cost_table()
    inference_table(df)
    # sensitivity: final checkpoints
    dff = load("final")
    if (dff.method.isin(LEARNED)).any():
        main_tables(dff, sets, tag="_finalckpt")
    print("analysis written to", AN, "and", FIG)
