"""Live demo: trained RL rule selectors vs. fixed dispatching rules on fresh job streams.

Streams come from a separate DEMO namespace, so they never overlap the training, validation
or test streams used in the paper. Nothing is written to results/ or analysis/.

  python scripts/demo.py                          # scenario A, 20 streams, summary table
  python scripts/demo.py --scenario B-out         # heavy transient overload
  python scripts/demo.py --trace 12               # also show the first 12 decisions, step by step
  python scripts/demo.py --plot                   # also plot queue length over time (one stream)
  python scripts/demo.py --list                   # list available scenarios
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.features import Normalizer  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.policies import FixedRule, RandomRule, SB3Policy  # noqa: E402
from dispatch.sim import DispatchSim  # noqa: E402

NS_DEMO = 7  # not used by any experiment (train=1, val=2, test=3, pilot=4, norm=5, action=9)
RULES = ["FIFO", "SPT", "EDD"]


def load_learned(run_id, ckpt="best"):
    from stable_baselines3 import DQN, PPO
    rd = ROOT / "results" / "runs" / run_id
    run = json.loads((rd / "run.json").read_text())
    cls = DQN if run["algo"] == "dqn" else PPO
    model = cls.load(rd / f"{ckpt}.zip", device="cpu")
    norm = Normalizer.load(ROOT / "configs" / run["normalizer"])
    name = f"{run['algo'].upper()}-{run['regime'].capitalize()}"
    return SB3Policy(model, norm, name)


def run_stream(policy, js, idx, trace=0):
    policy.reset(idx, 0)
    sim = DispatchSim(js)
    pending = sim.reset()
    counts, t_inf, shown = [0, 0, 0], 0.0, 0
    while pending:
        t0 = time.perf_counter()
        a = policy.act(sim)
        t_inf += time.perf_counter() - t0
        c = sim.candidates()
        if len(set(c)) > 1:  # count only decisions where the rules pick different jobs
            counts[a] += 1
        if shown < trace:
            picks = "  ".join(f"{RULES[r]}->job{c[r]:<4d}(p={sim.p[c[r]]:4.2f})" for r in range(3))
            agree = "all rules agree" if len(set(c)) == 1 else ""
            print(f"  t={sim.t:7.2f}  queue={len(sim.queue):3d}  {picks}  =>  chooses {RULES[a]:4s} {agree}")
            shown += 1
        pending = sim.step(a)
    m = episode_metrics(sim)
    m.update(n_fifo=counts[0], n_spt=counts[1], n_edd=counts[2], t_inf=t_inf)
    return m, sim


def queue_curve(sim):
    jt = sim.job_table()
    ev = np.concatenate([jt["arrival_time"], jt["start_time"]])
    d = np.concatenate([np.ones(sim.n), -np.ones(sim.n)])
    o = np.lexsort((d, ev))  # at equal times apply the start (-1) before the arrival (+1)
    return ev[o], np.cumsum(d[o])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", default="A")
    ap.add_argument("--n", type=int, default=20, help="number of job streams")
    ap.add_argument("--seed", type=int, default=0, help="offset for the demo streams")
    ap.add_argument("--model-seed", type=int, default=0, help="training seed of the models (0-4)")
    ap.add_argument("--trace", type=int, default=0, help="show the first K decisions of DQN-Normal")
    ap.add_argument("--plot", action="store_true", help="plot queue length over time")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    cfg = S.load()
    sets = S.test_sets(cfg, include_sweeps=False)
    if a.list or a.scenario not in sets:
        for k, v in sets.items():
            sp = {x: y for x, y in v["spec"].items() if x not in ("name", "T_arr", "due_k")}
            print(f"  {k:10s} {sp}")
        return
    spec = sets[a.scenario]["spec"]
    import torch
    torch.set_num_threads(1)

    print(f"\nScenario {a.scenario}: {a.n} fresh streams (demo namespace, unseen in training/test)")
    streams = S.streams(spec, NS_DEMO, 1000 + a.seed, a.n)
    print(f"  ~{np.mean([s.n for s in streams]):.0f} jobs per stream, load rho = {spec['arrival_rate']}")

    print("Loading trained models (best-validation checkpoints) ...")
    ms = a.model_seed
    policies = [FixedRule(0, "FIFO"), FixedRule(2, "EDD"), RandomRule(0), FixedRule(1, "SPT")]
    for rid in (f"main_dqn_normal_s{ms}", f"main_dqn_mixed_s{ms}",
                f"main_ppo_normal_s{ms}", f"main_ppo_mixed_s{ms}"):
        policies.append(load_learned(rid))

    if a.trace:
        print(f"\nFirst {a.trace} decisions of {policies[4].name} on stream 0:")
        run_stream(policies[4], streams[0], 0, trace=a.trace)

    res, sims = {}, {}
    for pol in policies:
        t0 = time.perf_counter()
        rows = []
        for i, js in enumerate(streams):
            m, sim = run_stream(pol, js, i)
            rows.append(m)
            if i == 0:
                sims[pol.name] = sim
        res[pol.name] = (rows, time.perf_counter() - t0)

    spt = np.array([r["mean_wait"] for r in res["SPT"][0]])
    print(f"\n{'method':13s} {'mean wait':>9s} {'vs SPT':>8s} {'p95 wait':>8s} {'max wait':>8s}"
          f" {'miss rate':>9s} {'SPT share':>9s} {'us/dec':>7s} {'time':>6s}")
    print("-" * 86)
    for name, (rows, el) in res.items():
        mw = np.array([r["mean_wait"] for r in rows])
        dec = sum(r["n_decisions"] for r in rows)
        dist = sum(r["n_fifo"] + r["n_spt"] + r["n_edd"] for r in rows)
        spt_sh = sum(r["n_spt"] for r in rows) / max(1, dist)
        us = 1e6 * sum(r["t_inf"] for r in rows) / max(1, dec)
        rel = 100 * (mw.mean() / spt.mean() - 1)
        print(f"{name:13s} {mw.mean():9.3f} {rel:+7.2f}% {np.mean([r['p95_wait'] for r in rows]):8.2f}"
              f" {np.mean([r['max_wait'] for r in rows]):8.2f} {np.mean([r['miss_rate'] for r in rows]):9.3f}"
              f" {100 * spt_sh:8.1f}% {us:7.1f} {el:5.1f}s")
    print("\n'SPT share' = share of SPT among decisions where the rules pick different jobs.")
    print("Paper result: learned selectors end up close to SPT but do not beat it.\n")

    if a.plot:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 4))
        for name, col in (("FIFO", "tab:gray"), ("EDD", "tab:olive"), ("SPT", "black"),
                          ("DQN-Normal", "tab:blue"), ("PPO-Mixed", "tab:orange")):
            t, q = queue_curve(sims[name])
            ax.step(t, q, where="post", label=name, color=col, lw=1.2 if name != "SPT" else 1.8)
        meta = streams[0].meta
        if "burst_start" in meta:
            s0 = meta["burst_start"]
            ax.axvspan(s0, s0 + meta["burst_dur"], color="red", alpha=0.08,
                       label=f"burst (x{meta['burst_mult']:.1f})")
        ax.set_xlabel("time (units of mean processing time)")
        ax.set_ylabel("waiting jobs")
        ax.set_title(f"Queue length over time, scenario {a.scenario}, stream 0")
        ax.legend(ncol=6, fontsize=8)
        fig.tight_layout()
        out = ROOT / "figures" / "demo_queue.png"
        fig.savefig(out, dpi=150)
        print(f"Saved {out.relative_to(ROOT)}")
        plt.show()


if __name__ == "__main__":
    main()
