"""Protocol v3 A6 analysis (post-hoc diagnostic). All gains relative to SPT on the ESTIMATES (the deployable rule), same
streams, ratio of mean per-stream mean waiting, 95% stream-bootstrap intervals. Exact columns use the streams solved by
BOTH exact variants. Output: analysis/v3/a6_privileged.csv, a6_privileged.tex"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R2 = ROOT / "results_v2" / "raw"
R3 = ROOT / "results_v3" / "raw" / "privileged"
OUT = ROOT / "analysis" / "v3"
NOISE = ["A-s0", "A-s0.25", "A-s0.5", "A-s1", "L-hi-s0.5", "B-out-s0.5", "C-in-s0.5"]
B = 10_000


def main():
    spt = pd.read_csv(R2 / "test_SPT.csv")
    ro = pd.read_csv(R2 / "test_Oracle-Rollout.csv")
    rng = np.random.default_rng(6)
    rows = []
    for sc in NOISE:
        f = R3 / f"{sc}.csv"
        if not f.exists():
            continue
        p = pd.read_csv(f).sort_values("stream_idx")
        h = pd.read_csv(R2 / "headroom" / f"{sc}.csv").sort_values("stream_idx")
        n = p.n_jobs.to_numpy()
        base = spt[spt.scenario == sc].sort_values("stream_idx").mean_wait.to_numpy()
        cols = {"SPT-True": p.W_spt_true.to_numpy() / n,
                "Rollout-Est": ro[ro.scenario == sc].sort_values("stream_idx").mean_wait.to_numpy(),
                "Rollout-True": p.W_rollout_true.to_numpy() / n}
        both = h.exact_solved.to_numpy() & p.exact_true_solved.to_numpy()
        row = dict(scenario=sc, n=len(p), solved_both=int(both.sum()))
        d_all = rng.multinomial(len(n), np.full(len(n), 1 / len(n)), size=B) / len(n)
        for k, v in cols.items():
            r = 100 * (1 - (d_all @ v) / (d_all @ base))
            row.update({k: 100 * (1 - v.mean() / base.mean()), k + "_lo": np.percentile(r, 2.5),
                        k + "_hi": np.percentile(r, 97.5)})
        if both.sum():
            m = int(both.sum())
            d = rng.multinomial(m, np.full(m, 1 / m), size=B) / m
            for k, v in (("Exact-Est", h.W_exact.to_numpy() / n), ("Exact-True", p.W_exact_true.to_numpy() / n)):
                r = 100 * (1 - (d @ v[both]) / (d @ base[both]))
                row.update({k: 100 * (1 - v[both].mean() / base[both].mean()), k + "_lo": np.percentile(r, 2.5),
                            k + "_hi": np.percentile(r, 97.5)})
        rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(OUT / "a6_privileged.csv", index=False)
    f = lambda v: "--" if pd.isna(v) else f"{v:.2f}"  # noqa: E731
    lines = [r"\begin{tabular}{lrrrrrr}\toprule",
             r"Set & SPT-True & Rollout-Est & Rollout-True & solved & Exact-Est & Exact-True\\\midrule"]
    for _, r in T.iterrows():
        lines.append(f"{r.scenario} & {f(r['SPT-True'])} & {f(r['Rollout-Est'])} & {f(r['Rollout-True'])} & "
                     f"{r.solved_both} & {f(r.get('Exact-Est'))} & {f(r.get('Exact-True'))}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (OUT / "a6_privileged.tex").write_text("\n".join(lines) + "\n")
    print(T.round(2).to_string())


if __name__ == "__main__":
    main()
