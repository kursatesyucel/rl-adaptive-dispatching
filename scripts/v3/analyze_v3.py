"""Protocol v3 §6 analysis of the v3 test set (ns=12), written before the v3 test results were generated.
H6: DQN/PPO configurations vs SPT (95% two-level bootstrap, 40 cells). H7: TS vs SPT, TOST at +-0.5% (90% stream
bootstrap). H8: capture of the exact clairvoyant gain on solved streams (scenarios with >= 50 solved streams).
Also: all methods relative to SPT on all/solved/unsolved streams; ns=12 coverage; common-state comparison.
Outputs: analysis/v3/v3test_*.csv, v3test_numbers.json; tables analysis/v3/v3test_*.tex"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results_v3" / "raw"
OUT = ROOT / "analysis" / "v3"
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
B = 10_000
MARGIN = 0.5
CAPTURE_LIMIT = 0.25


def group_of(meta, mid):
    k = meta.get("kind")
    if k == "learned":
        return meta["method"]
    if mid.startswith("CB_"):
        return "CB-" + mid.split("_")[1].capitalize()
    if mid.startswith("CBX_"):
        return "CB-ext-" + mid.split("_")[1].capitalize()
    if mid.startswith("IL_"):
        return "IL-" + mid[3:]
    return mid


def load():
    groups = {}
    for js in sorted(RAW.glob("test_*.json")):
        meta = json.loads(js.read_text())
        mid = meta["method_id"]
        df = pd.read_csv(js.with_suffix(".csv"), float_precision="round_trip")
        groups.setdefault(group_of(meta, mid), []).append(df)
    data = {}
    for g, lst in groups.items():
        data[g] = {sc: np.stack([d[d.scenario == sc].sort_values("stream_idx").mean_wait.to_numpy() for d in lst])
                   for sc in MAIN}
    return data


def reps(M, d, rng):
    S = M.shape[0]
    c = rng.multinomial(S, np.full(S, 1 / S), size=B) / S if S > 1 else np.ones((B, 1))
    return np.einsum("bs,sj,bj->b", c, M, d)


def main():
    data = load()
    H = {sc: pd.read_csv(RAW / "headroom" / f"{sc}.csv").sort_values("stream_idx") for sc in MAIN}
    rng = np.random.default_rng(12)
    rows, cov = [], []
    online = [g for g in data if g.startswith(("TS", "CB", "IL", "DQN", "PPO"))]
    for sc in MAIN:
        h = H[sc]
        sv = h.exact_solved.to_numpy()
        ex = (h.W_exact / h.n_jobs).to_numpy()
        spt_h = (h.W_spt / h.n_jobs).to_numpy()
        assert np.allclose(spt_h, data["SPT"][sc][0])
        cov.append(dict(scenario=sc, total=len(h), solved=int(sv.sum()), coverage=100 * sv.mean(),
                        spt_mw_solved=spt_h[sv].mean() if sv.any() else np.nan,
                        spt_mw_unsolved=spt_h[~sv].mean() if (~sv).any() else np.nan,
                        exact_gain_solved=100 * (1 - ex[sv].mean() / spt_h[sv].mean()) if sv.any() else np.nan,
                        srpt_bound=100 * (1 - (h.W_lb_srpt / h.n_jobs).mean() / spt_h.mean())))
        for pop, mask in (("all", np.ones(len(sv), bool)), ("solved", sv), ("unsolved", ~sv)):
            n = int(mask.sum())
            if n == 0:
                continue
            d = rng.multinomial(n, np.full(n, 1 / n), size=B) / n
            s = data["SPT"][sc][:, mask]
            s_rep = d @ s[0]
            e_rep = d @ ex[mask] if pop == "solved" else None
            for g, Mall in data.items():
                M = Mall[sc][:, mask]
                m_rep = reps(M, d, rng)
                r = 100 * (m_rep / s_rep - 1)
                row = dict(scenario=sc, population=pop, n_streams=n, method=g, seeds=M.shape[0],
                           rel_to_spt=100 * (M.mean() / s.mean() - 1), lo=np.percentile(r, 2.5),
                           hi=np.percentile(r, 97.5), lo90=np.percentile(r, 5), hi90=np.percentile(r, 95))
                if pop == "solved":
                    cr = (s_rep - m_rep) / (s_rep - e_rep)
                    row.update(capture=(s.mean() - M.mean()) / (s.mean() - ex[mask].mean()),
                               capture_lo=np.percentile(cr, 2.5), capture_hi=np.percentile(cr, 97.5))
                rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(OUT / "v3test_rel_spt.csv", index=False)
    C = pd.DataFrame(cov)
    C.to_csv(OUT / "v3test_coverage.csv", index=False)
    A = T[T.population == "all"]
    nums = {}
    # H6
    h6 = A[A.method.isin(["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"])]
    nums["H6"] = dict(cells=len(h6), cells_lo_above_0=int((h6.lo > 0).sum()), min_lo=float(h6.lo.min()),
                      range=[float(h6.rel_to_spt.min()), float(h6.rel_to_spt.max())],
                      supported=bool((h6.lo > 0).all()))
    # H7
    ts = A[A.method == "TS"]
    nums["H7"] = dict(cells=len(ts), equivalent=int(((ts.lo90 > -MARGIN) & (ts.hi90 < MARGIN)).sum()),
                      supported=bool(((ts.lo90 > -MARGIN) & (ts.hi90 < MARGIN)).all()),
                      range=[float(ts.rel_to_spt.min()), float(ts.rel_to_spt.max())])
    # H8
    S = T[(T.population == "solved") & (T.n_streams >= 50) & T.method.isin(online)]
    nums["H8"] = dict(scenarios=sorted(S.scenario.unique().tolist()), cells=len(S),
                      max_capture=float(S.capture.max()), max_capture_cell=S.loc[S.capture.idxmax(),
                                                                                ["method", "scenario"]].tolist(),
                      supported=bool((S.capture < CAPTURE_LIMIT).all()))
    ro = T[(T.population == "solved") & (T.method == "Oracle-Rollout") & (T.n_streams >= 50)]
    nums["rollout_capture_range"] = [float(ro.capture.min()), float(ro.capture.max())]
    # common states
    st = []
    for f in sorted((RAW / "states").glob("spt_*.npz")):
        z = np.load(f)
        tab = pd.DataFrame(z["table"], columns=list(z["cols"]))
        odev = tab.deviates.values == 1
        for m, ch in zip(z["methods"], z["choices"]):
            st.append(dict(scenario=f.stem[4:], method=m, states=len(ch), oracle_dev=odev.sum(),
                           own_dev=int((ch > 0).sum()), hits=int((ch == 2).sum())))
    if st:
        Sd = pd.DataFrame(st)
        Sd["group"] = [group_of({"kind": "learned", "method": ("DQN" if "_dqn_" in m else "PPO") + "-" +
                                 ("Normal" if "_normal_" in m else "Mixed")} if m.startswith("e1_") else {}, m)
                       for m in Sd.method]
        G = Sd.groupby("group")[["states", "oracle_dev", "own_dev", "hits"]].sum()
        G["dev_rate"] = G.own_dev / G.states
        G["oracle_dev_rate"] = G.oracle_dev / G.states
        G["precision"] = G.hits / G.own_dev.clip(lower=1)
        G["recall"] = G.hits / G.oracle_dev
        G.to_csv(OUT / "v3test_common_states.csv")
    (OUT / "v3test_numbers.json").write_text(json.dumps(nums, indent=1, default=float))
    print(json.dumps(nums, indent=1, default=float))
    print(C.round(2).to_string())
    print(A.pivot_table(index="method", columns="scenario", values="rel_to_spt")[MAIN].round(2).to_string())
    if st:
        print(G.round(4).to_string())


if __name__ == "__main__":
    main()
