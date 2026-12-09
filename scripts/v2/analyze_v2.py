"""Revision v2 analysis, exactly as pre-specified in revision_v2/EXPERIMENTAL_PROTOCOL_V2.md section 8
(+ Amendment 1). Inputs: results_v2/raw/*.  Outputs: analysis/v2/v2_*.csv|tex, v2_numbers.json,
figures/v2/fig_v2_*.pdf|png.

Bootstrap: two-level (training seed x test stream), B = 10 000, percentile intervals. Within one replicate
the stream weights of a scenario are shared by all methods (paired design) and the seed weights of a
configuration are shared by all scenarios (one trained model is used on every scenario).
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch.stats import holm  # noqa: E402

import os  # noqa: E402
RAW = Path(os.environ.get("DISPATCH_V2_RAW", ROOT / "results_v2" / "raw"))
AN = Path(os.environ.get("DISPATCH_V2_AN", ROOT / "analysis" / "v2"))
FIG = Path(os.environ.get("DISPATCH_V2_FIG", ROOT / "figures" / "v2"))
B = 10_000
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
NOISE = ["A-s0", "A-s0.25", "A-s0.5", "A-s1", "L-hi-s0.5", "B-out-s0.5", "C-in-s0.5"]
MARGIN = 0.5


# ----------------------------------------------------------------------------------------- loading
def cfg_name(m):
    t, al = m["tag"], m["algo"].upper()
    if t == "e1":
        return f"{al}-{m['regime'].capitalize()}"
    if t == "e5":
        return f"{al}-Noisy"
    return f"{al}-g{m['gamma']:g}"


def load():
    data = {}   # (config, ckpt) -> {scenario: array (S, n)} ; fixed -> (1, n)
    seeds = {}
    learned = []
    for js in sorted(RAW.glob("test_*.json")):
        m = json.loads(js.read_text())
        df = pd.read_csv(js.with_suffix(".csv"), float_precision="round_trip")
        if m["kind"] == "learned":
            learned.append((cfg_name(m), m["ckpt"], m["seed"], df))
        else:
            key = (df.method_id.iloc[0], "-")
            data[key] = {sc: g.sort_values("stream_idx").mean_wait.to_numpy()[None, :]
                         for sc, g in df.groupby("scenario")}
    tmp = {}
    for c, ck, s, df in learned:
        tmp.setdefault((c, ck), []).append((s, df))
    for key, lst in tmp.items():
        lst.sort(key=lambda x: x[0])
        seeds[key] = [s for s, _ in lst]
        data[key] = {sc: np.stack([d[d.scenario == sc].sort_values("stream_idx").mean_wait.to_numpy()
                                   for _, d in lst]) for sc in lst[0][1].scenario.unique()}
    return data, seeds


# --------------------------------------------------------------------------------------- bootstrap
class Boot:
    """Holds shared replicate weights so that all statistics are computed on the same resamples."""

    def __init__(self, data, scenarios, seed=0):
        rng = np.random.default_rng(seed)
        self.d = {}
        for sc in scenarios:
            n = next(v[sc].shape[1] for v in data.values() if sc in v)
            self.d[sc] = rng.multinomial(n, np.full(n, 1 / n), size=B) / n
        self.c = {}
        for key, v in data.items():
            S = next(iter(v.values())).shape[0]
            self.c[key] = (rng.multinomial(S, np.full(S, 1 / S), size=B) / S) if S > 1 else np.ones((B, 1))

    def rep(self, data, key, sc):
        return np.einsum("bs,sj,bj->b", self.c[key], data[key][sc], self.d[sc])


def ci(rep, level=95):
    a = (100 - level) / 2
    return np.percentile(rep, [a, 100 - a])


def seed_signflip(dseed):
    """Exact two-sided sign-flip test over seeds on per-seed statistics (mean of dseed under H0 = 0)."""
    dseed = np.asarray(dseed, float)
    S = len(dseed)
    obs = abs(dseed.mean())
    null = np.array([abs((np.array(s) * dseed).mean()) for s in itertools.product([-1, 1], repeat=S)])
    return float((null >= obs - 1e-15).mean())


# ------------------------------------------------------------------------------------------ analyses
def rel_table(data, bt, configs, ref, scen, ckpt="best"):
    """100*(MW_cfg/MW_ref - 1) per scenario with 95% interval + seed-level sign-flip p."""
    rows = []
    for c in configs:
        k = (c, ckpt)
        if k not in data:
            continue
        for sc in scen:
            a, b = data[k][sc], data[ref][sc]
            pt = 100 * (a.mean() / b.mean() - 1)
            r = 100 * (bt.rep(data, k, sc) / bt.rep(data, ref, sc) - 1)
            lo, hi = ci(r)
            dseed = 100 * (a.mean(1) / b.mean() - 1)
            rows.append(dict(config=c, ckpt=ckpt, scenario=sc, rel=pt, lo=lo, hi=hi,
                             seed_min=dseed.min(), seed_max=dseed.max(), p_seed=seed_signflip(dseed)))
    return pd.DataFrame(rows)


def mixed_normal(data, bt, spt):
    rows = []
    for al in ("DQN", "PPO"):
        km, kn = (f"{al}-Mixed", "best"), (f"{al}-Normal", "best")
        for sc in MAIN:
            pt = 100 * (data[km][sc].mean() - data[kn][sc].mean()) / data[spt][sc].mean()
            r = 100 * (bt.rep(data, km, sc) - bt.rep(data, kn, sc)) / bt.rep(data, spt, sc)
            lo90, hi90 = ci(r, 90)
            lo95, hi95 = ci(r, 95)
            rows.append(dict(algo=al, scenario=sc, diff=pt, lo90=lo90, hi90=hi90, lo95=lo95, hi95=hi95,
                             equivalent=bool(lo90 > -MARGIN and hi90 < MARGIN)))
    return pd.DataFrame(rows)


def gamma_table(data, bt, spt, seeds):
    rows, per_sc = [], []
    for al in ("DQN", "PPO"):
        k0 = (f"{al}-Normal", "best")
        for g in ("0.99", "0.999", "1"):
            k = (f"{al}-g{g}", "best")
            if k not in data:
                continue
            reps, pts = [], []
            for sc in MAIN:
                s = data[spt][sc].mean()
                r = 100 * (bt.rep(data, k, sc) - bt.rep(data, k0, sc)) / bt.rep(data, spt, sc)
                p = 100 * (data[k][sc].mean() - data[k0][sc].mean()) / s
                reps.append(r)
                pts.append(p)
                lo, hi = ci(r)
                per_sc.append(dict(algo=al, gamma=g, scenario=sc, diff=p, lo=lo, hi=hi))
            avg = np.mean(reps, 0)
            assert seeds[k] == seeds[k0]
            dseed = np.mean([100 * (data[k][sc].mean(1) - data[k0][sc].mean(1)) / data[spt][sc].mean()
                             for sc in MAIN], 0)
            lo, hi = ci(avg)
            rows.append(dict(algo=al, gamma=g, avg_diff=float(np.mean(pts)), lo=lo, hi=hi,
                             p_seed=seed_signflip(dseed)))
    T = pd.DataFrame(rows)
    adj = holm({i: p for i, p in enumerate(T.p_seed)})
    T["p_holm"] = [adj[i] for i in range(len(T))]
    return T, pd.DataFrame(per_sc)


def headroom(data, bt, spt):
    rows = []
    hr = {f.stem: pd.read_csv(f) for f in (RAW / "headroom").glob("*.csv")}
    rng = np.random.default_rng(1)
    for sc in MAIN + NOISE + ["S-hi"]:
        row = dict(scenario=sc)
        if ("Oracle-Rollout", "-") in data and sc in data[("Oracle-Rollout", "-")]:
            k = ("Oracle-Rollout", "-")
            r = 100 * (1 - bt.rep(data, k, sc) / bt.rep(data, spt, sc))
            row.update(rollout=100 * (1 - data[k][sc].mean() / data[spt][sc].mean()),
                       rollout_lo=ci(r)[0], rollout_hi=ci(r)[1])
        if sc in hr:
            h = hr[sc]
            mw = lambda col, m: (h.loc[m, col] / h.loc[m, "n_jobs"]).to_numpy()  # noqa: E731
            sv = h.exact_solved.to_numpy()
            row.update(n_streams=len(h), n_solved=int(sv.sum()))
            for name, col, mask in (("exact", "W_exact", sv), ("srpt_bound", "W_lb_srpt", np.ones(len(h), bool))):
                if mask.sum() == 0:
                    continue
                a, b = mw(col, mask), mw("W_spt", mask)
                w = rng.multinomial(len(a), np.full(len(a), 1 / len(a)), size=B) / len(a)
                r = 100 * (1 - (w @ a) / (w @ b))
                row.update({name: 100 * (1 - a.mean() / b.mean()), f"{name}_lo": ci(r)[0], f"{name}_hi": ci(r)[1]})
            if sv.sum():   # rollout on the solved subset, for a like-for-like comparison with exact
                k = ("Oracle-Rollout", "-")
                if k in data and sc in data[k]:
                    a = data[k][sc][0][sv]
                    b = data[spt][sc][0][sv]
                    row["rollout_on_solved"] = 100 * (1 - a.mean() / b.mean())
        rows.append(row)
    return pd.DataFrame(rows)


def noise_rules(data, bt, spt):
    rows = []
    for m in ("FIFO", "EDD", "HRRN", "Oracle-Rollout"):
        k = (m, "-")
        if k not in data:
            continue
        for sc in NOISE:
            r = 100 * (bt.rep(data, k, sc) / bt.rep(data, spt, sc) - 1)
            rows.append(dict(method=m, scenario=sc, rel=100 * (data[k][sc].mean() / data[spt][sc].mean() - 1),
                             lo=ci(r)[0], hi=ci(r)[1]))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------- output
def fmt_ci(p, lo, hi, d=2):
    return f"{p:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def tex_matrix(T, rows, cols, rowkey, colkey, cell, path, first="Scenario", labels=None):
    lines = ["\\begin{tabular}{l" + "r" * len(cols) + "}", "\\toprule",
             first + " & " + " & ".join(labels or cols) + " \\\\", "\\midrule"]
    for r in rows:
        vals = []
        for c in cols:
            x = T[(T[rowkey] == r) & (T[colkey] == c)]
            vals.append(cell(x.iloc[0]) if len(x) else "--")
        lines.append(f"{r} & " + " & ".join(vals) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    path.write_text("\n".join(lines))


def figures(H1, MN, G, HR, NR):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 10, "legend.fontsize": 8.5,
                         "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    FIG.mkdir(parents=True, exist_ok=True)
    cols = {"DQN-Normal": "#1f6fd1", "DQN-Mixed": "#7fb2ee", "PPO-Normal": "#e3622b", "PPO-Mixed": "#f2a57f",
            "DQN-Noisy": "#14806b", "PPO-Noisy": "#8a5cc4"}
    # Figure 1: H1 excess over SPT (E1 configurations) + headroom
    fig, ax = plt.subplots(figsize=(10, 3.6))
    cfgs = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]
    x = np.arange(len(MAIN))
    w = 0.17
    for i, c in enumerate(cfgs):
        t = H1[(H1.config == c) & (H1.ckpt == "best")].set_index("scenario").loc[MAIN]
        ax.errorbar(x + (i - 1.5) * w, t.rel, yerr=[t.rel - t.lo, t.hi - t.rel], fmt="o", ms=4,
                    color=cols[c], label=c, capsize=2, lw=1.2)
    h = HR.set_index("scenario").loc[MAIN]
    ax.bar(x, -h.rollout, width=0.8, color="#999", alpha=0.35, label="Oracle-Rollout gain (negative)")
    if "exact" in h:
        ax.scatter(x, -h.exact, marker="_", s=260, color="k", label="exact optimum gain on solved streams (negative)",
                   zorder=3)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x, MAIN)
    ax.set_ylabel("mean waiting vs SPT [%]")
    ax.set_title("v2: learned selectors (10 seeds, best-validation checkpoints) and the headroom of rule switching")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v2_excess_headroom.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    # Figure 2: Mixed - Normal with equivalence margin
    fig, ax = plt.subplots(figsize=(10, 3.0))
    for i, al in enumerate(("DQN", "PPO")):
        t = MN[MN.algo == al].set_index("scenario").loc[MAIN]
        xx = x + (i - 0.5) * 0.25
        c = "#1f6fd1" if al == "DQN" else "#e3622b"
        ax.errorbar(xx, t["diff"], yerr=[t["diff"] - t.lo90, t.hi90 - t["diff"]], fmt="o", ms=4, color=c,
                    capsize=2, label=f"{al}: 90% interval")
        ax.errorbar(xx, t["diff"], yerr=[t["diff"] - t.lo95, t.hi95 - t["diff"]], fmt="none", color=c, alpha=0.35,
                    lw=3, label=f"{al}: 95% interval")
    ax.axhspan(-MARGIN, MARGIN, color="#2a9d55", alpha=0.10, label=f"equivalence margin ±{MARGIN}%")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x, MAIN)
    ax.set_ylabel("Mixed − Normal [% of SPT]")
    ax.set_title("v2 controlled comparison: common normaliser and common validation set")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v2_mixed_normal.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    # Figure 3: noise
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3))
    sig = [0, 0.25, 0.5, 1.0]
    scA = ["A-s0", "A-s0.25", "A-s0.5", "A-s1"]
    for m, c in (("FIFO", "#888"), ("EDD", "#444"), ("HRRN", "#b08a00")):
        t = NR[NR.method == m].set_index("scenario")
        if len(t):
            axes[0].errorbar(sig, t.loc[scA].rel, yerr=[t.loc[scA].rel - t.loc[scA].lo, t.loc[scA].hi - t.loc[scA].rel],
                             marker="o", color=c, label=m, capsize=2)
    axes[0].set_xlabel("estimation noise σ (scenario A)")
    axes[0].set_ylabel("mean waiting vs SPT [%]")
    axes[0].set_title("fixed rules relative to SPT on estimates")
    axes[0].legend(frameon=False)
    for c in ("DQN-Normal", "PPO-Normal", "DQN-Noisy", "PPO-Noisy"):
        t = H1[(H1.config == c) & (H1.ckpt == "best")].set_index("scenario")
        if all(s in t.index for s in scA):
            axes[1].errorbar(sig, t.loc[scA].rel, yerr=[t.loc[scA].rel - t.loc[scA].lo, t.loc[scA].hi - t.loc[scA].rel],
                             marker="o", ms=4, color=cols[c], label=c, capsize=2)
    t = HR.set_index("scenario")
    if "rollout" in t:
        axes[1].plot(sig, -t.loc[scA].rollout, "k--", label="Oracle-Rollout (negative gain)")
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set_xlabel("estimation noise σ (scenario A)")
    axes[1].set_title("learned selectors relative to SPT on estimates")
    axes[1].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v2_noise.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    # Figure 4: gamma
    fig, ax = plt.subplots(figsize=(5.5, 3.0))
    for i, al in enumerate(("DQN", "PPO")):
        t = G[G.algo == al]
        c = "#1f6fd1" if al == "DQN" else "#e3622b"
        xx = np.arange(len(t)) + (i - 0.5) * 0.2
        ax.errorbar(xx, t.avg_diff, yerr=[t.avg_diff - t.lo, t.hi - t.avg_diff], fmt="o", color=c, label=al, capsize=3)
    ax.set_xticks(range(3), ["γ=0.99", "γ=0.999", "γ=1"])
    ax.axhline(0, color="k", lw=0.8)
    ax.set_ylabel("vs γ=0.9, mean of 10 scenarios\n[% of SPT]")
    ax.legend(frameon=False)
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v2_gamma.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    AN.mkdir(parents=True, exist_ok=True)
    data, seeds = load()
    spt = ("SPT", "-")
    bt = Boot(data, MAIN + NOISE)
    learned = sorted({k[0] for k in data if k[1] != "-"})
    n_seeds = {f"{k[0]}|{k[1]}": len(v) for k, v in seeds.items()}
    H1 = pd.concat([rel_table(data, bt, learned, spt, MAIN + NOISE, ck) for ck in ("best", "final")])
    base = rel_table(data, bt, [], spt, MAIN)
    fixed = []
    for m in ("FIFO", "EDD", "HRRN", "RandomRule_s0", "RandomRule_s1", "RandomRule_s2", "Oracle-Rollout"):
        k = (m, "-")
        if k in data:
            for sc in MAIN + NOISE:
                r = 100 * (bt.rep(data, k, sc) / bt.rep(data, spt, sc) - 1)
                fixed.append(dict(method=m, scenario=sc, rel=100 * (data[k][sc].mean() / data[spt][sc].mean() - 1),
                                  lo=ci(r)[0], hi=ci(r)[1]))
    FX = pd.DataFrame(fixed)
    MN = mixed_normal(data, bt, spt)
    G, Gsc = gamma_table(data, bt, spt, seeds)
    HR = headroom(data, bt, spt)
    NR = noise_rules(data, bt, spt)
    e1 = H1[(H1.ckpt == "best") & H1.config.isin(["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"])
            & H1.scenario.isin(MAIN)].copy()
    adj = holm({i: p for i, p in zip(e1.index.astype(str) + e1.config + e1.scenario, e1.p_seed)})
    e1["p_seed_holm"] = [adj[k] for k in e1.index.astype(str) + e1.config + e1.scenario]
    for name, T in (("h1_rel_spt", H1), ("h1_e1_holm", e1), ("fixed_rel_spt", FX), ("h3_mixed_normal", MN),
                    ("h4_gamma", G), ("h4_gamma_per_scenario", Gsc), ("h2_headroom", HR), ("h5_noise_rules", NR)):
        T.to_csv(AN / f"v2_{name}.csv", index=False)
    # LaTeX tables
    cfgs = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]
    tex_matrix(H1[H1.ckpt == "best"], MAIN, cfgs, "scenario", "config",
               lambda r: fmt_ci(r.rel, r.lo, r.hi), AN / "v2_table_h1.tex")
    tex_matrix(MN, MAIN, ["DQN", "PPO"], "scenario", "algo",
               lambda r: fmt_ci(r["diff"], r.lo90, r.hi90) + ("$^{\\equiv}$" if r.equivalent else ""),
               AN / "v2_table_h3.tex")
    hcols = [c for c in ("rollout", "exact", "srpt_bound") if c in HR]
    HRl = HR.melt(id_vars=["scenario"] + [c for c in HR if c.endswith(("_lo", "_hi")) or c in ("n_solved", "n_streams")],
                  value_vars=hcols, var_name="q", value_name="v")
    tex_matrix(HRl, MAIN + NOISE + ["S-hi"], hcols, "scenario", "q",
               lambda r: fmt_ci(r.v, r[f"{r.q}_lo"], r[f"{r.q}_hi"]) if pd.notna(r.v) else "--",
               AN / "v2_table_h2.tex",
               labels=[{"rollout": "Oracle-Rollout", "exact": "exact (solved)", "srpt_bound": "SRPT bound"}[c]
                       for c in hcols])
    num = dict(n_seeds=n_seeds,
               h1_min_rel=float(e1.rel.min()), h1_max_rel=float(e1.rel.max()),
               h1_any_ci_below_zero=bool((e1.hi < 0).any()), h1_n_ci_above_zero=int((e1.lo > 0).sum()),
               h1_n=len(e1),
               h3_n_equivalent=int(MN.equivalent.sum()), h3_n=len(MN),
               h2_rollout_max=float(HR.set_index("scenario").loc[MAIN].rollout.max()) if "rollout" in HR else None,
               h2_exact_max=float(HR.set_index("scenario").loc[MAIN].exact.max()) if "exact" in HR else None,
               h4=G.to_dict(orient="records"))
    (AN / "v2_numbers.json").write_text(json.dumps(num, indent=1, default=float))
    figures(H1, MN, G, HR, NR)
    print(json.dumps({k: v for k, v in num.items() if k != "h4"}, indent=1, default=float))


if __name__ == "__main__":
    main()
