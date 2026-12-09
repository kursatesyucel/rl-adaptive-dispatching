"""revision v2 (P0, audit item A3): component-wise scheduling latency by queue length.

At each decision epoch of SPT-driven trajectories, every component is timed on the SAME
simulator state (all components are pure functions of the state; the simulator is not advanced
while timing). Simulator event advancement is NOT part of any measured latency.

Components (per decision):
  feature_extraction   raw_features(sim)                       learned policies only
  normalization        Normalizer(x)                            learned policies only
  nn_forward           policy network forward pass (torch, no SB3 wrapper)
  sb3_predict          model.predict(obs) (SB3 wrapper incl. tensor conversion)
  rule_selection       fixed rule: return its id | learned: feature + normalization + sb3_predict
  job_selection        select(rule, queue, ...)  (the job the chosen rule picks)
  end_to_end           rule_selection + job_selection, timed as one call

Workloads come from a separate namespace (NS_BENCH = 8) so no training/validation/test stream is used.
Output: analysis/v2/latency_calls.csv (summary), analysis/v2/latency_meta.json, figures/v2/fig_latency_vs_queue.pdf
"""
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.sim import DispatchSim, select, SPT  # noqa: E402
from dispatch.workload import make_stream  # noqa: E402

NS_BENCH = 8
BINS = [(2, 5), (6, 10), (11, 25), (26, 50), (51, 100), (101, 10**9)]
BIN_LAB = ["2–5", "6–10", "11–25", "26–50", "51–100", "100+"]
STATES_PER_BIN = 200   # decision states sampled per queue-length bin
REPEATS = 30           # timed calls per state and component
WARMUP = 300


def workload_specs():
    base = dict(T_arr=300, arrival_rate=0.8, processing=dict(kind="lognormal", mean=1.0, cv=1.0), due_k=[2, 6])
    return [dict(base, name="normal"),
            dict(base, name="burst3.5", burst=dict(mult=3.5, dur=60)),
            dict(base, name="burst5", burst=dict(mult=5.0, dur=60))]   # only to reach queues > 100


def collect_states():
    """Return {bin: [sim snapshots]} by replaying SPT and copying sims at decision epochs."""
    import copy
    out = {b: [] for b in BIN_LAB}
    for si, spec in enumerate(workload_specs()):
        for idx in range(40):
            sim = DispatchSim(make_stream(spec, NS_BENCH, si, idx))
            pending = sim.reset()
            while pending:
                q = len(sim.queue)
                for (lo, hi), lab in zip(BINS, BIN_LAB):
                    if lo <= q <= hi and len(out[lab]) < STATES_PER_BIN * 4:
                        out[lab].append(copy.deepcopy(sim))
                pending = sim.step(SPT)
    rng = np.random.default_rng(0)
    return {k: [v[i] for i in sorted(rng.choice(len(v), min(len(v), STATES_PER_BIN), replace=False))]
            for k, v in out.items() if v}


def timeit(fn, n):
    t = np.empty(n)
    pc = time.perf_counter_ns
    for i in range(n):
        t0 = pc()
        fn()
        t[i] = pc() - t0
    return t / 1e3  # microseconds


def main():
    import torch
    torch.set_num_threads(1)
    from stable_baselines3 import DQN, PPO
    models = {}
    for rid, cls in (("main_dqn_normal_s0", DQN), ("main_ppo_normal_s0", PPO)):
        rd = ROOT / "results" / "runs" / rid
        run = json.loads((rd / "run.json").read_text())
        m = cls.load(rd / "best.zip", device="cpu")
        m.policy.set_training_mode(False)
        models[rid.split("_")[1].upper()] = (m, Normalizer.load(ROOT / "configs" / run["normalizer"]))

    states = collect_states()
    rows = []
    for lab, sims in states.items():
        print(f"bin {lab}: {len(sims)} states", flush=True)
        for k, sim in enumerate(sims):
            q, arr, p, due = sim.queue, sim.arr, sim.p, sim.due
            if k == 0:   # warm-up on the first state of each bin
                for m, nz in models.values():
                    timeit(lambda: m.predict(nz(raw_features(sim)), deterministic=True), WARMUP)
                timeit(lambda: select(SPT, q, arr, p, due), WARMUP)
            rec = lambda comp, meth, t: rows.extend(  # noqa: E731
                dict(bin=lab, q_len=len(q), method=meth, component=comp, us=x) for x in t)
            for rule, rn in ((0, "FIFO"), (1, "SPT"), (2, "EDD")):
                rec("rule_selection", rn, timeit(lambda: rule, REPEATS))
                rec("job_selection", rn, timeit(lambda: select(rule, q, arr, p, due), REPEATS))
                rec("end_to_end", rn, timeit(lambda: select((lambda: rule)(), q, arr, p, due), REPEATS))
            x = raw_features(sim)
            for name, (m, nz) in models.items():
                obs = nz(x)
                th = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
                if name == "DQN":
                    fwd = lambda: m.policy.q_net(th)  # noqa: E731
                else:
                    fwd = lambda: m.policy.get_distribution(th).distribution.logits  # noqa: E731
                with torch.no_grad():
                    rec("nn_forward", name, timeit(fwd, REPEATS))
                rec("feature_extraction", name, timeit(lambda: raw_features(sim), REPEATS))
                rec("normalization", name, timeit(lambda: nz(x), REPEATS))
                rec("sb3_predict", name, timeit(lambda: m.predict(obs, deterministic=True), REPEATS))
                rec("rule_selection", name,
                    timeit(lambda: m.predict(nz(raw_features(sim)), deterministic=True), REPEATS))
                a = int(m.predict(obs, deterministic=True)[0])
                rec("job_selection", name, timeit(lambda: select(a, q, arr, p, due), REPEATS))
                rec("end_to_end", name, timeit(
                    lambda: select(int(m.predict(nz(raw_features(sim)), deterministic=True)[0]), q, arr, p, due),
                    REPEATS))
    D = pd.DataFrame(rows)
    out = ROOT / "analysis" / "v2"
    out.mkdir(parents=True, exist_ok=True)
    S = D.groupby(["bin", "method", "component"])["us"].agg(
        n="size", mean="mean", median="median", std="std",
        p95=lambda s: np.percentile(s, 95), p99=lambda s: np.percentile(s, 99)).reset_index()
    S["bin"] = pd.Categorical(S["bin"], BIN_LAB, ordered=True)
    S = S.sort_values(["bin", "method", "component"])
    S.to_csv(out / "latency_summary.csv", index=False)
    qmean = D.groupby("bin")["q_len"].mean().reindex(BIN_LAB)
    meta = dict(
        date=time.strftime("%Y-%m-%dT%H:%M:%S"), platform=platform.platform(),
        processor=platform.processor(), python=platform.python_version(), torch=torch.__version__,
        torch_threads=torch.get_num_threads(), cpu_count=os.cpu_count(),
        states_per_bin={k: len(v) for k, v in states.items()}, repeats_per_state=REPEATS,
        warmup_calls=WARMUP, timer="time.perf_counter_ns", mean_queue_length_per_bin=qmean.round(1).to_dict(),
        note="Single process, no other experiments running. Simulator advancement excluded.")
    (out / "latency_meta.json").write_text(json.dumps(meta, indent=1))
    fig_latency(S)
    print(S[S.component == "end_to_end"].pivot(index="bin", columns="method", values="median").round(2))


def fig_latency(S):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e1e0d9", "legend.frameon": False})
    figd = ROOT / "figures" / "v2"
    figd.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    x = np.arange(len(BIN_LAB))
    cols = {"SPT": "#1f1f1e", "FIFO": "#898781", "EDD": "#52514e", "DQN": "#2a78d6", "PPO": "#eb6834"}
    e2e = S[S.component == "end_to_end"]
    for m in ("FIFO", "SPT", "EDD", "DQN", "PPO"):
        g = e2e[e2e.method == m].set_index("bin").reindex(BIN_LAB)
        axes[0].plot(x, g["median"], marker="o", color=cols[m], label=m)
        axes[0].fill_between(x, g["median"], g["p95"], color=cols[m], alpha=0.12, lw=0)
    axes[0].set_yscale("log")
    axes[0].set_title("end-to-end scheduling latency (median; band to p95)", fontsize=10)
    axes[0].set_ylabel("µs per decision (log scale)")
    comp = ["feature_extraction", "normalization", "sb3_predict", "job_selection"]
    ccol = ["#1baf7a", "#eda100", "#6250d6", "#898781"]
    w = 0.38
    for k, m in enumerate(("DQN", "PPO")):
        bottom = np.zeros(len(BIN_LAB))
        for c, cc in zip(comp, ccol):
            v = S[(S.method == m) & (S.component == c)].set_index("bin").reindex(BIN_LAB)["median"].to_numpy()
            axes[1].bar(x + (k - 0.5) * w, v, w * 0.95, bottom=bottom, color=cc,
                        label=c.replace("_", " ") if k == 0 else None)
            bottom += v
        for xi, b in zip(x, bottom):
            axes[1].text(xi + (k - 0.5) * w, b, m, ha="center", va="bottom", fontsize=7)
    axes[1].set_title("learned selectors: median component latency", fontsize=10)
    axes[1].set_ylabel("µs per decision")
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(BIN_LAB)
        ax.set_xlabel("queue length at the decision", labelpad=2)
    axes[0].legend(fontsize=8.5, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    axes[1].set_ylim(0, 300)
    axes[1].legend(fontsize=8, loc="upper left", ncol=2)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(figd / f"fig_latency_vs_queue.{ext}", bbox_inches="tight", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
