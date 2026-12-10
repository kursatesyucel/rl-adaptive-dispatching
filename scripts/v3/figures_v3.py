"""Figures for revision v3. fig_v3_matched: v2 test set, solved streams only (same streams for every method), learned
selectors, Oracle-Rollout and the exact optimum relative to SPT; unsolved scenarios are marked, not drawn as zero.
fig_v3_online: v3 test set (ns=12), all streams, online selectors relative to SPT and Oracle-Rollout.
Inputs: analysis/v3/a3_matched_subsets.csv, a2_coverage.csv, v3test_rel_spt.csv, v3test_coverage.csv."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
AN = ROOT / "analysis" / "v3"
FIG = ROOT / "figures" / "v3"
FIG.mkdir(parents=True, exist_ok=True)
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
STY = {"DQN-Normal": ("o", "#4C72B0", "none"), "DQN-Mixed": ("o", "#4C72B0", "#4C72B0"),
       "PPO-Normal": ("s", "#DD8452", "none"), "PPO-Mixed": ("s", "#DD8452", "#DD8452")}


def matched():
    T = pd.read_csv(AN / "a3_matched_subsets.csv")
    C = pd.read_csv(AN / "a2_coverage.csv").set_index("scenario")
    S = T[T.population == "solved"]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    x = np.arange(len(MAIN))
    for i, sc in enumerate(MAIN):
        g = S[S.scenario == sc].set_index("method")
        if g.empty:
            ax.text(i, -0.7, "no stream\nsolved\n(exact)", ha="center", va="center", fontsize=7, color="#555")
            ax.text(i, 0.85, "n=0", ha="center", fontsize=7)
            continue
        for m, val, c in (("Exact", "Exact", "k"), ("Oracle-Rollout", "Oracle-Rollout", "#888")):
            r = g.loc[m]
            ax.errorbar(i + (0.28 if m == "Exact" else 0.18), r.rel_to_spt, yerr=[[r.rel_to_spt - r.lo], [r.hi - r.rel_to_spt]],
                        fmt="D" if m == "Exact" else "v", color=c, ms=4, capsize=2, lw=0.8,
                        label=m if i == 0 else None)
        for k, (m, (mk, col, fc)) in enumerate(STY.items()):
            r = g.loc[m]
            ax.errorbar(i - 0.27 + 0.11 * k, r.rel_to_spt, yerr=[[r.rel_to_spt - r.lo], [r.hi - r.rel_to_spt]], fmt=mk,
                        color=col, mfc=fc, ms=4, capsize=2, lw=0.8, label=m if i == 0 else None)
        ax.text(i, 0.85, f"n={int(C.loc[sc, 'solved'])}", ha="center", fontsize=7)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(MAIN)
    ax.set_ylabel("mean waiting vs SPT (%)\n(solved streams; negative = better)")
    ax.set_ylim(-3.0, 1.0)
    ax.set_xlim(-0.6, len(MAIN) - 0.4)
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False, fontsize=8)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v3_matched.{ext}", dpi=200)


def online():
    f = AN / "v3test_rel_spt.csv"
    if not f.exists():
        return
    T = pd.read_csv(f)
    A = T[T.population == "all"]
    # primary CB (7-123% worse) omitted for scale; stated in the caption
    show = [("DQN-Normal", "o", "#4C72B0"), ("DQN-Mixed", "o", "#9DB4D9"), ("PPO-Normal", "s", "#DD8452"),
            ("PPO-Mixed", "s", "#F0B98D"), ("TS", "^", "#55A868"), ("CB-ext-Normal", "x", "#C44E52"),
            ("IL-LogReg", "D", "#8172B2"), ("IL-HGB", "P", "#64B5CD"), ("Oracle-Rollout", "v", "#666666")]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for k, (m, mk, col) in enumerate(show):
        g = A[A.method == m].set_index("scenario").reindex(MAIN)
        if g.rel_to_spt.isna().all():
            continue
        xx = np.arange(len(MAIN)) - 0.36 + 0.09 * k
        ax.errorbar(xx, g.rel_to_spt, yerr=[g.rel_to_spt - g.lo, g.hi - g.rel_to_spt], fmt=mk, color=col, ms=4,
                    capsize=2, lw=0.8, label=m)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(np.arange(len(MAIN)))
    ax.set_xticklabels(MAIN)
    ax.set_ylabel("mean waiting vs SPT (%)\n(Study 3 test set, all streams)")
    ax.set_yscale("symlog", linthresh=1.0)
    ax.set_ylim(-1.6, 40)
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False, fontsize=8)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_v3_online.{ext}", dpi=200)


if __name__ == "__main__":
    matched()
    online()
