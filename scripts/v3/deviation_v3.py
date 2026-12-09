"""Protocol v3 A7 (post-hoc, descriptive): decision-level datasets for the oracle-deviation analysis on the v2 main
test streams (ns=10, first 50 streams per scenario) and exact action values on the S-hi instances (ns=11).

  traj=oracle : states visited by Oracle-Rollout; traj=spt : states visited by SPT (common states for all policies).
At every state with >= 2 distinct candidates we store online features (no future information), the SPT-continuation
cost of each rule's job (diagnostic target, uses the future), the oracle choice, and the greedy choices of the 40 v2
E1 models (DQN/PPO x Normal/Mixed x 10 seeds, best checkpoints) evaluated on exactly these states.
Outputs: results_v3/raw/deviation/<traj>_<scenario>.npz, results_v3/raw/deviation/shi_exact.csv
  python scripts/v3/deviation_v3.py all"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1, scenarios_v2 as SV  # noqa: E402
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.online_v3 import oracle_label  # noqa: E402
from dispatch.oracles_v3 import action_values  # noqa: E402
from dispatch.sim import DispatchSim, SPT, run_policy  # noqa: E402

OUT = ROOT / "results_v3" / "raw" / "deviation"
N_STREAMS = 50


def burst_active(js, t):
    m = js.meta
    if "burst_start" not in m:
        return 0
    return int(m["burst_start"] <= t < m["burst_start"] + m["burst_dur"])


def collect(name, traj):
    s = SV.eval_sets(SV.load(), ("test",))[name]
    rows, X = [], []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], N_STREAMS)):
        sim = DispatchSim(js)
        pending = sim.reset()
        k = 0
        adv_sum = 0.0
        while pending:
            c = sim.candidates()
            lab, cost = oracle_label(sim)
            if len(set(c)) > 1:
                p = np.array([sim.p_obs[j] for j in sim.queue])
                ps = np.sort(p)
                X.append(raw_features(sim))
                rows.append(dict(scenario=name, stream=i, k=k, t=sim.t, q_len=len(sim.queue), q_work=p.sum(),
                                 p_var=p.var(), dp12=ps[1] - ps[0], wait_max=max(sim.t - sim.arr[j] for j in sim.queue),
                                 burst=burst_active(js, sim.t), cost_fifo=cost[0], cost_spt=cost[1], cost_edd=cost[2],
                                 oracle=lab, deviates=int(c[lab] != c[SPT]), adv=cost[1] - cost[lab],
                                 same_fe=int(c[0] == c[2])))
            adv_sum += cost[1] - cost[lab] if traj == "oracle" else 0.0
            pending = sim.step(lab if traj == "oracle" else SPT)
            k += 1
        if traj == "oracle":   # telescoping identity: sum of one-step advantages = W_SPT - W_Rollout
            w_spt = run_policy(js, lambda s_: SPT).wait_integral
            rows.append(dict(scenario=name, stream=i, k=-1, adv=adv_sum, cost_spt=w_spt, cost_fifo=sim.wait_integral))
    return pd.DataFrame(rows), np.asarray(X)


def learned_choices(X):
    from stable_baselines3 import DQN, PPO
    import torch
    torch.set_num_threads(1)
    norm = Normalizer.load(ROOT / "configs" / "v2" / "normalizer_common.json")
    obs = norm(X)
    out = {}
    for rd in sorted((ROOT / "results_v2" / "runs").glob("e1_*")):
        run = json.loads((rd / "run.json").read_text())
        model = (DQN if run["algo"] == "dqn" else PPO).load(rd / "best.zip", device="cpu")
        a, _ = model.predict(obs, deterministic=True)
        out[run["run_id"]] = np.asarray(a, np.int8)
    return out


def one(name, traj):
    out = OUT / f"{traj}_{name}.npz"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    d, X = collect(name, traj)
    lc = learned_choices(X)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, X=X, table=d.to_records(index=False), runs=np.array(list(lc)),
                        choices=np.stack(list(lc.values())))
    print("done", traj, name, flush=True)


def shi_exact():
    """Exact vs rollout action values at SPT-trajectory states of the S-hi instances (all solved)."""
    out = OUT / "shi_exact.csv"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    s = SV.eval_sets(SV.load(), ("small",))["S-hi"]
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        sim = DispatchSim(js)
        pending = sim.reset()
        while pending:
            c = sim.candidates()
            if len(set(c)) > 1:
                ex = action_values(sim, "exact")
                ro = action_values(sim, "rollout")
                jS = c[SPT]
                bex = min(ex, key=lambda j: (ex[j][0] - (1e-12 if j == jS else 0)))
                bro = min(ro, key=lambda j: (ro[j][0] - (1e-12 if j == jS else 0)))
                rows.append(dict(stream=i, q_len=len(sim.queue), exact_adv=ex[jS][0] - ex[bex][0],
                                 rollout_adv=ro[jS][0] - ro[bro][0], exact_dev=int(bex != jS),
                                 rollout_dev=int(bro != jS), agree=int(bex == bro)))
            pending = sim.step(SPT)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("done shi_exact", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "all":
        names = list(SV.eval_sets(SV.load(), ("test",)))
        jobs = [[n, t] for t in ("oracle", "spt") for n in names] + [["shi_exact"]]
        procs = [subprocess.Popen([sys.executable, __file__, *j]) for j in jobs]
        print("rc", [p.wait() for p in procs])
    elif sys.argv[1] == "shi_exact":
        shi_exact()
    else:
        one(sys.argv[1], sys.argv[2])
