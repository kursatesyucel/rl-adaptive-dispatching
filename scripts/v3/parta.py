"""Protocol v3, Part A (post-hoc re-analysis of the stored v2 results; nothing is selected).
A2 coverage and solved/unsolved workload comparison; A3 matched subsets; A4 equivalence-margin sensitivity;
A5 interval precision. Outputs: analysis/v3/*.csv, *.tex, a3_numbers.json.
Gains/excesses use the v2 definition: ratio of the means (over streams, and seeds) of per-stream mean waiting."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "v2"))
import analyze_v2 as A  # noqa: E402
from dispatch import scenarios as S1, scenarios_v2 as SV  # noqa: E402

RAW = ROOT / "results_v2" / "raw"
OUT = ROOT / "analysis" / "v3"
OUT.mkdir(parents=True, exist_ok=True)
B = 10_000
MAIN = A.MAIN
CONFIGS = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]


def headroom():
    h = pd.concat([pd.read_csv(f) for f in sorted((RAW / "headroom").glob("*.csv"))])
    return {sc: g.sort_values("stream_idx").reset_index(drop=True) for sc, g in h.groupby("scenario")}


def stream_chars(name, s):
    """Realised workload characteristics of every stream of an evaluation set (regenerated, deterministic)."""
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        p = js.processing
        rows.append(dict(stream_idx=i, realised_load=p.sum() / s["spec"]["T_arr"], p_cv=p.std() / p.mean(),
                         burst_mult=js.meta.get("burst_mult", np.nan), burst_dur=js.meta.get("burst_dur", np.nan)))
    return pd.DataFrame(rows)


def a2(H):
    spt = pd.read_csv(RAW / "test_SPT.csv")
    ro = pd.read_csv(RAW / "test_Oracle-Rollout.csv")
    sets = SV.eval_sets(SV.load(), ("test", "noise_test", "small"))
    cov, comp = [], []
    for sc in MAIN + A.NOISE + ["S-hi"]:
        h = H[sc]
        ch = stream_chars(sc, sets[sc])
        d = h.merge(ch, on="stream_idx")
        mw_spt = d.W_spt / d.n_jobs
        if sc != "S-hi":
            g = spt[spt.scenario == sc].sort_values("stream_idx").reset_index(drop=True)
            r = ro[ro.scenario == sc].sort_values("stream_idx").reset_index(drop=True)
            assert (g.stream_idx.values == d.stream_idx.values).all()
            d["mean_queue"] = g.total_wait / g.makespan
            d["max_queue"] = g.max_queue
            d["mw_ro"] = r.mean_wait.values
        sv = d.exact_solved.values
        mw_ex = d.W_exact / d.n_jobs
        row = dict(scenario=sc, total=len(d), solved=int(sv.sum()), coverage=100 * sv.mean(),
                   spt_mw_solved=mw_spt[sv].mean() if sv.any() else np.nan,
                   spt_mw_unsolved=mw_spt[~sv].mean() if (~sv).any() else np.nan,
                   exact_gain_solved=100 * (1 - mw_ex[sv].mean() / mw_spt[sv].mean()) if sv.any() else np.nan)
        if "mw_ro" in d:
            row["rollout_gain_solved"] = 100 * (1 - d.mw_ro[sv].mean() / mw_spt[sv].mean()) if sv.any() else np.nan
            row["rollout_gain_unsolved"] = (100 * (1 - d.mw_ro[~sv].mean() / mw_spt[~sv].mean())
                                            if (~sv).any() else np.nan)
            row["rollout_gain_all"] = 100 * (1 - d.mw_ro.mean() / mw_spt.mean())
        cov.append(row)
        for grp, m in (("solved", sv), ("unsolved", ~sv)):
            if not m.any():
                continue
            x = d[m]
            comp.append(dict(scenario=sc, group=grp, n=int(m.sum()), n_jobs=x.n_jobs.mean(),
                             n_decisions=x.n_decisions.mean(),
                             mean_queue=x.mean_queue.mean() if "mean_queue" in x else np.nan,
                             max_queue=x.max_queue.mean() if "max_queue" in x else np.nan,
                             realised_load=x.realised_load.mean(), p_cv=x.p_cv.mean(),
                             spt_mean_wait=(x.W_spt / x.n_jobs).mean(), burst_mult=x.burst_mult.mean(),
                             burst_dur=x.burst_dur.mean(), dp_states_median=x.nodes.median(),
                             dp_states_note="censored at 1e5" if grp == "unsolved" else ""))
    C, D = pd.DataFrame(cov), pd.DataFrame(comp)
    C.to_csv(OUT / "a2_coverage.csv", index=False)
    D.to_csv(OUT / "a2_solved_vs_unsolved.csv", index=False)
    # LaTeX: coverage table (main + noise + S-hi)
    f = lambda v, d=2: "--" if pd.isna(v) else f"{v:.{d}f}"  # noqa: E731
    lines = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule",
             r"Scenario & Streams & Solved & Cov.\,(\%) & \multicolumn{2}{c}{SPT mean wait} & Exact gain & "
             r"\multicolumn{2}{c}{Rollout gain (\%)}\\",
             r" & & & & solved & unsolved & solved (\%) & solved & all\\", r"\midrule"]
    for _, r in C.iterrows():
        lines.append(f"{r.scenario} & {r.total} & {r.solved} & {r.coverage:.1f} & {f(r.spt_mw_solved)} & "
                     f"{f(r.spt_mw_unsolved)} & {f(r.exact_gain_solved)} & {f(r.get('rollout_gain_solved'))} & "
                     f"{f(r.get('rollout_gain_all'))}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (OUT / "a2_coverage.tex").write_text("\n".join(lines) + "\n")
    return C, D


def boot_ratio(num, den, seeds_num=1, seeds_den=1, rng=None):
    """Replicates of mean(num)/mean(den) with shared stream weights; num/den arrays (S, n)."""
    n = num.shape[1]
    d = rng.multinomial(n, np.full(n, 1 / n), size=B) / n
    def rep(m):
        S = m.shape[0]
        c = rng.multinomial(S, np.full(S, 1 / S), size=B) / S if S > 1 else np.ones((B, 1))
        return np.einsum("bs,sj,bj->b", c, m, d), d
    return rep, d


def a3(H):
    data, _ = A.load()
    spt = data[("SPT", "-")]
    methods = {"FIFO": ("FIFO", "-"), "EDD": ("EDD", "-"), "HRRN": ("HRRN", "-"),
               "Oracle-Rollout": ("Oracle-Rollout", "-")}
    methods.update({c: (c, "best") for c in CONFIGS})
    rng = np.random.default_rng(3)
    rows = []
    for sc in MAIN:
        h = H[sc]
        sv = h.exact_solved.to_numpy()
        ex = (h.W_exact / h.n_jobs).to_numpy()[None, :]
        bf = np.min(np.stack([data[(m, "-")][sc][0] for m in ("FIFO", "SPT", "EDD")]), 0)[None, :]
        allm = dict(methods)
        for pop, mask in (("all", np.ones(len(sv), bool)), ("solved", sv), ("unsolved", ~sv)):
            n = int(mask.sum())
            if n == 0:
                continue
            d = rng.multinomial(n, np.full(n, 1 / n), size=B) / n
            s_m = spt[sc][:, mask]
            s_rep = d @ s_m[0]
            ex_rep = d @ ex[0, mask] if pop == "solved" else None
            cands = {**{k: data[v][sc] for k, v in allm.items()}, "Oracle-BestFixed": bf}
            if pop == "solved":
                cands["Exact"] = ex
            for name, M in cands.items():
                Mm = M[:, mask]
                S = Mm.shape[0]
                c = rng.multinomial(S, np.full(S, 1 / S), size=B) / S if S > 1 else np.ones((B, 1))
                m_rep = np.einsum("bs,sj,bj->b", c, Mm, d)
                pt = 100 * (Mm.mean() / s_m.mean() - 1)
                r = 100 * (m_rep / s_rep - 1)
                row = dict(scenario=sc, population=pop, n_streams=n, method=name, rel_to_spt=pt,
                           lo=np.percentile(r, 2.5), hi=np.percentile(r, 97.5))
                if pop == "solved":
                    gap_pt = 100 * (Mm.mean() / ex[0, mask].mean() - 1)
                    gr = 100 * (m_rep / ex_rep - 1)
                    cap_pt = (s_m.mean() - Mm.mean()) / (s_m.mean() - ex[0, mask].mean())
                    cr = (s_rep - m_rep) / (s_rep - ex_rep)
                    row.update(rel_to_exact=gap_pt, rel_to_exact_lo=np.percentile(gr, 2.5),
                               rel_to_exact_hi=np.percentile(gr, 97.5), capture=cap_pt,
                               capture_lo=np.percentile(cr, 2.5), capture_hi=np.percentile(cr, 97.5))
                rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(OUT / "a3_matched_subsets.csv", index=False)
    return T


def a4():
    data, _ = A.load()
    bt = A.Boot(data, MAIN + A.NOISE, seed=0)     # same replicate weights as the v2 analysis
    spt = ("SPT", "-")
    mn = A.mixed_normal(data, bt, spt)
    rows = []
    for _, r in mn.iterrows():
        sm = data[spt][r.scenario].mean()
        for M in (0.10, 0.25, 0.50, 1.00):
            eq = (r.lo90 > -M) and (r.hi90 < M)
            diff = (r.lo95 > 0) or (r.hi95 < 0)
            rows.append(dict(algo=r.algo, scenario=r.scenario, margin=M, diff_pct=r["diff"], lo90=r.lo90,
                             hi90=r.hi90, lo95=r.lo95, hi95=r.hi95, abs_diff_wait=r["diff"] / 100 * sm,
                             decision="equivalent" if eq else ("different" if diff else "inconclusive")))
    T = pd.DataFrame(rows)
    T.to_csv(OUT / "a4_equivalence_sensitivity.csv", index=False)
    S = T.groupby(["margin", "algo", "decision"]).size().unstack(fill_value=0)
    S.to_csv(OUT / "a4_equivalence_summary.csv")
    return T, S


def a5():
    h1 = pd.read_csv(ROOT / "analysis" / "v2" / "v2_h1_rel_spt.csv")
    h1 = h1[h1.ckpt == "best"]
    small = h1[(h1.lo.round(2) == 0) | (h1.hi.round(2) == 0)]
    out = dict(n_cells=len(h1), min_lo=float(h1.lo.min()), n_lo_le_0=int((h1.lo <= 0).sum()),
               cells_shown_as_0_00=small[["config", "scenario", "rel", "lo", "hi"]].to_dict("records"))
    (OUT / "a5_interval_precision.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    H = headroom()
    C, D = a2(H)
    print(C.round(2).to_string())
    T = a3(H)
    print(T[T.population == "solved"].round(3).to_string())
    T4, S4 = a4()
    print(S4)
    print(json.dumps(a5(), indent=1))
