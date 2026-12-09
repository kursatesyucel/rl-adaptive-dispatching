"""Revision audit (post hoc, 2026-12-07): independent re-computation of Tables 2-3 from results/raw and
record checks. Does NOT use src/dispatch/stats.py or scripts/analyze.py (independent implementation),
does NOT run any model or touch any stream. Reads only recorded files.

  python scripts/audit_reproduce.py   -> analysis/audit/*.csv, analysis/audit/audit_records.json
"""
import glob
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, AN = ROOT / "results" / "raw", ROOT / "analysis"
OUT = AN / "audit"
OUT.mkdir(parents=True, exist_ok=True)
MAIN = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
CFG = {"DQN-N": "dqn_normal", "DQN-M": "dqn_mixed", "PPO-N": "ppo_normal", "PPO-M": "ppo_mixed"}


def raw(mid):
    return pd.read_csv(RAW / f"test_{mid}.csv")


def mat(cfg, metric, scen, ckpt="best"):
    rows = []
    for s in range(5):
        d = raw(f"main_{cfg}_s{s}_{ckpt}")
        d = d[d.scenario == scen].sort_values("stream_idx")
        rows.append(d[metric].to_numpy())
    return np.vstack(rows)


def vec(rule, metric, scen):
    d = raw(rule)
    return d[d.scenario == scen].sort_values("stream_idx")[metric].to_numpy()


def boot_rel(W, v, B=10000, seed=12345):
    """Independent two-level bootstrap: resample seed rows and stream columns with replacement
    (same stream draw for W and v) and return W-mean / v-mean - 1."""
    rng = np.random.default_rng(seed)
    S, n = W.shape
    out = np.empty(B)
    for b in range(B):
        si = rng.integers(0, S, S)
        sj = rng.integers(0, n, n)
        out[b] = W[np.ix_(si, sj)].mean() / v[sj].mean() - 1
    return np.percentile(out, [2.5, 97.5])


def parse_tex(path):
    """rows of numbers from a booktabs tabular body."""
    res = {}
    for line in Path(path).read_text().splitlines():
        if "&" not in line or line.startswith("Scenario") or line.strip().startswith("&"):
            continue
        cells = [c.strip().rstrip("\\").strip() for c in line.split("&")]
        res[cells[0]] = cells[1:]
    return res


# ---------------- Table 2 (rel vs SPT, best ckpt) -------------------------------------------
t2_paper = parse_tex(AN / "table_rel_vs_spt.tex")
rows = []
for sc in MAIN:
    spt = vec("SPT", "mean_wait", sc)
    pv = t2_paper[sc]
    rows.append(dict(scenario=sc, col="SPT", recomputed=round(spt.mean(), 3), paper=float(pv[1]),
                     lo=None, hi=None, paper_lo=None, paper_hi=None))
    for k, (name, cfg) in enumerate(CFG.items()):
        W = mat(cfg, "mean_wait", sc)
        r = 100 * (W.mean() / spt.mean() - 1)
        lo, hi = 100 * boot_rel(W, spt)
        m = re.match(r"(-?[\d.]+) \[(-?[\d.]+), (-?[\d.]+)\]", pv[2 + k])
        rows.append(dict(scenario=sc, col=name, recomputed=round(r, 2), paper=float(m.group(1)),
                         lo=round(lo, 2), hi=round(hi, 2), paper_lo=float(m.group(2)),
                         paper_hi=float(m.group(3))))
T2 = pd.DataFrame(rows)
T2["point_match"] = (T2.recomputed - T2.paper).abs() <= 0.005 + 1e-9
T2["ci_absdiff_max"] = np.maximum((T2.lo - T2.paper_lo).abs(), (T2.hi - T2.paper_hi).abs())
T2.to_csv(OUT / "table2_recomputed_vs_paper.csv", index=False)

# ---------------- Table 3 (fixed rules: mean, p95) -----------------------------------------
t3_paper = parse_tex(AN / "table_fixed_rules.tex")
rows = []
for sc in MAIN:
    pv = t3_paper[sc]
    for k, (rule, metric) in enumerate([(r, "mean_wait") for r in ["SPT", "EDD", "FIFO", "RandomRule_s0"]]
                                       + [(r, "p95_wait") for r in ["SPT", "EDD", "FIFO", "RandomRule_s0"]]):
        x = vec(rule, metric, sc).mean()
        nd = 2 if metric == "mean_wait" else 1
        rows.append(dict(scenario=sc, rule=rule, metric=metric, recomputed=round(x, nd),
                         paper=float(pv[k]), match=abs(round(x, nd) - float(pv[k])) < 1e-9))
T3 = pd.DataFrame(rows)
T3.to_csv(OUT / "table3_recomputed_vs_paper.csv", index=False)

# ---------------- p95 of learned models on all main scenarios (item 7) ----------------------
rows = []
for sc in MAIN:
    for rule in ["SPT", "EDD", "FIFO"]:
        for metric in ["mean_wait", "p95_wait", "max_wait"]:
            rows.append(dict(scenario=sc, method=rule, metric=metric, value=vec(rule, metric, sc).mean()))
    for name, cfg in CFG.items():
        for metric in ["mean_wait", "p95_wait", "max_wait"]:
            W = mat(cfg, metric, sc)
            rows.append(dict(scenario=sc, method=name, metric=metric, value=W.mean(),
                             seed_min=W.mean(1).min(), seed_max=W.mean(1).max()))
P = pd.DataFrame(rows)
P.to_csv(OUT / "tail_metrics_all_methods.csv", index=False)
# per-stream ordering on B-out: in how many streams is SPT's p95 above EDD's / FIFO's?
bo = {r: vec(r, "p95_wait", "B-out") for r in ["SPT", "EDD", "FIFO"]}
bo_mw = {r: vec(r, "mean_wait", "B-out") for r in ["SPT", "EDD", "FIFO"]}

# ---------------- records -----------------------------------------------------------------
runs = [json.loads(Path(f).read_text()) for f in glob.glob(str(ROOT / "results/runs/*/run.json"))]
main = [r for r in runs if r["run_id"].startswith("main_")]
hp = [r for r in runs if r["run_id"].startswith("hp")]
tests = [json.loads(Path(f).read_text()) for f in glob.glob(str(RAW / "test_*.json"))]
rec = dict(
    n_main_runs=len(main), main_status={r["run_id"]: r["status"] for r in main},
    main_configs=sorted({f'{r["algo"]}_{r["regime"]}' for r in main}),
    main_seeds=sorted({r["seed"] for r in main}),
    main_decision_steps={f'{r["algo"]}': sorted({r["decision_steps"] for r in main if r["algo"] == a})
                         for a in ("dqn", "ppo") for r in main if r["algo"] == a},
    main_validation_sets=sorted({r["validation_set"] for r in main}),
    main_best_step={r["run_id"]: r["best_step"] for r in main},
    main_code_versions={cv: sorted(r["run_id"] for r in main if r["code_version"] == cv)
                        for cv in {r["code_version"] for r in main}},
    main_packages=sorted({json.dumps(r["packages"], sort_keys=True) for r in main}),
    main_started_min=min(r["started"] for r in main), main_finished_max=max(r["finished"] for r in main),
    main_wall_mean_by_cfg=pd.DataFrame(main).groupby(["algo", "regime"]).wall_seconds.mean().round(0)
    .reset_index().to_dict("records"),
    n_hp_runs=len(hp), hp_status=sorted({r["status"] for r in hp}),
    hp_code_versions={cv: sum(r["code_version"] == cv for r in hp) for cv in {r["code_version"] for r in hp}},
    hp_steps=sorted({r["decision_steps"] for r in hp}), hp_seeds=sorted({r["seed"] for r in hp}),
    hp_failed_dirs_present=[r["run_id"] for r in hp if r["status"] == "failed"],
    failed_attempt_logs=len(glob.glob(str(ROOT / "logs/failed_attempt0/*.log"))),
    n_test_eval_files=len(tests), test_ns=sorted({t["ns"] for t in tests}),
    test_smoke=sorted({t["smoke"] for t in tests}),
    test_started_min=min(t["started"] for t in tests), test_finished_max=max(t["finished"] for t in tests),
    test_code_versions=sorted({t["code_version"] for t in tests}),
    test_rows=sorted({t["n_rows"] for t in tests}),
    frozen_file_time="see protocol/FROZEN_v1.0.md header",
    B_out_streams_SPT_p95_gt_EDD=int((bo["SPT"] > bo["EDD"]).sum()),
    B_out_streams_SPT_p95_gt_FIFO=int((bo["SPT"] > bo["FIFO"]).sum()),
    B_out_streams_SPT_mean_lt_EDD=int((bo_mw["SPT"] < bo_mw["EDD"]).sum()),
    B_out_streams_SPT_mean_lt_FIFO=int((bo_mw["SPT"] < bo_mw["FIFO"]).sum()),
    t2_point_mismatches=int((~T2.point_match).sum()), t2_ci_max_absdiff_pp=float(T2.ci_absdiff_max.max()),
    t3_mismatches=int((~T3.match).sum()),
)
(OUT / "audit_records.json").write_text(json.dumps(rec, indent=1))
print(json.dumps({k: v for k, v in rec.items() if k not in ("main_status", "main_best_step")}, indent=1))
print(T2[~T2.point_match])
print(T3[~T3.match])
print(P[(P.scenario == "B-out")].round(2).to_string())
