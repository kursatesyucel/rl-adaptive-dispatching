"""Protocol v3 step 4: one-time evaluation on the independent v3 test set (ns=12; the ten v2 main scenarios,
scenario ids 10-19, 200 streams each). Requires the frozen configs/v3/selected.json. Raw files are never overwritten.

  python scripts/v3/eval_v3.py method <id>     # id: FIFO SPT EDD HRRN Oracle-Rollout TS CB_<regime>_s<seed>
                                               #     IL_<model> or an E1 run id (e1_dqn_normal_s1000 ...)
  python scripts/v3/eval_v3.py headroom <scenario>
  python scripts/v3/eval_v3.py states <scenario>   # SPT-trajectory states, first 50 streams: oracle labels and the
                                                   # choices of every online method (common-state comparison)
  python scripts/v3/eval_v3.py all
"""
import json
import pickle
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1, scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import JobRule, RolloutOracle, exact_oracle, srpt_lower_bound  # noqa: E402
from dispatch.evaluate import evaluate  # noqa: E402
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.online_v3 import BanditSelector, ClassifierSelector, ThresholdSelector, oracle_label  # noqa: E402
from dispatch.policies import FixedRule, SB3Policy  # noqa: E402
from dispatch.runlog import code_version, package_versions, write_new  # noqa: E402
from dispatch.sim import DispatchSim, SPT, run_policy  # noqa: E402
from dispatch.workload import NS_TEST_V3  # noqa: E402

RAW = ROOT / "results_v3" / "raw"
PB = ROOT / "results_v3" / "partb"
NORM = ROOT / "configs" / "v2" / "normalizer_common.json"
SEL = json.loads((ROOT / "configs" / "v3" / "selected.json").read_text())


def test_sets():
    sets = SV.eval_sets(SV.load(), ("test",))
    for v in sets.values():
        v["ns"] = NS_TEST_V3
    return sets


class RulePolicy:
    def __init__(self, f, name):
        self.f, self.name = f, name

    def reset(self, idx, scen_id):
        pass

    def act(self, sim):
        return int(self.f(sim))


def make_policy(mid):
    """Returns (policy or JobRule, meta)."""
    norm = Normalizer.load(NORM)
    if mid in ("FIFO", "SPT", "EDD"):
        return FixedRule(("FIFO", "SPT", "EDD").index(mid), mid), dict(kind="fixed")
    if mid == "HRRN":
        return JobRule("hrrn"), dict(kind="expanded")
    if mid == "Oracle-Rollout":
        return RulePolicy(RolloutOracle(), mid), dict(kind="clairvoyant")
    if mid == "TS":
        t = SEL["TS"]
        return RulePolicy(ThresholdSelector(t["tw"], t["tp"], t["tq"]), mid), dict(kind="online", **t)
    if mid.startswith("CB_") or mid.startswith("CBX_"):
        key = "cb_" + mid.split("_", 1)[1]
        beta = np.load(PB / f"{key}.npz")["beta"]
        d = SEL["CB" if mid.startswith("CB_") else "CB_ext"][key]["delta"]
        return RulePolicy(BanditSelector(beta, norm, d), mid), dict(kind="online", delta=d)
    if mid.startswith("IL_"):
        name = mid[3:]
        model = pickle.loads((PB / f"il_{name}.pkl").read_bytes())
        tau = SEL["IL"][name]["tau"]
        return RulePolicy(ClassifierSelector(model, norm, tau), mid), dict(kind="online", tau=tau)
    from stable_baselines3 import DQN, PPO
    rd = ROOT / "results_v2" / "runs" / mid
    run = json.loads((rd / "run.json").read_text())
    model = (DQN if run["algo"] == "dqn" else PPO).load(rd / "best.zip", device="cpu")
    return SB3Policy(model, Normalizer.load(ROOT / run["normalizer"]), mid), dict(
        kind="learned", algo=run["algo"], regime=run["regime"], seed=run["seed"], ckpt="best",
        method=f"{run['algo'].upper()}-{run['regime'].capitalize()}")


def method(mid):
    out = RAW / f"test_{mid}.csv"
    if out.exists():
        raise SystemExit(f"exists, not overwriting: {out}")
    import torch
    torch.set_num_threads(1)
    pol, meta = make_policy(mid)
    meta.update(method_id=mid, code_version=code_version(), packages=package_versions(),
                started=time.strftime("%Y-%m-%dT%H:%M:%S"))
    rows = []
    for name, s in test_sets().items():
        streams = S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])
        if isinstance(pol, JobRule):
            r = []
            for idx, js in enumerate(streams):
                sim = DispatchSim(js)
                pend = sim.reset()
                while pend:
                    pend = sim.step_job(pol.pick(sim))
                m = episode_metrics(sim)
                m.update(stream_idx=idx)
                r.append(m)
        else:
            r, _ = evaluate(pol, streams, s["scen_id"])
        for x in r:
            x.update(scenario=name, method_id=mid, method=meta.get("method", mid))
        rows += r
    RAW.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    meta.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), n_rows=len(rows))
    write_new(RAW / f"test_{mid}.json", meta)
    print("done", mid, flush=True)


def headroom(name):
    out = RAW / "headroom" / f"{name}.csv"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    s = test_sets()[name]
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        spt = run_policy(js, lambda sim: SPT)
        t0 = time.perf_counter()
        try:
            W, nodes = exact_oracle(js, max_nodes=100_000)
            ok = True
        except RuntimeError:
            W, nodes, ok = float("nan"), 100_000, False
        rows.append(dict(scenario=name, stream_idx=i, n_jobs=js.n, n_decisions=spt.n_decisions,
                         W_spt=spt.wait_integral, W_exact=W, exact_solved=ok, nodes=nodes,
                         exact_s=time.perf_counter() - t0, W_lb_srpt=srpt_lower_bound(js)))
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("done headroom", name, flush=True)


def online_ids():
    ids = ["TS"] + [f"CB_{k[3:]}" for k in SEL["CB"]] + [f"CBX_{k[3:]}" for k in SEL["CB_ext"]]
    ids += [f"IL_{k}" for k in SEL["IL"]]
    ids += sorted(p.name for p in (ROOT / "results_v2" / "runs").glob("e1_*"))
    return ids


def states(name):
    out = RAW / "states" / f"spt_{name}.npz"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    import torch
    torch.set_num_threads(1)
    s = test_sets()[name]
    pols = {mid: make_policy(mid)[0] for mid in online_ids()}
    rows, choices = [], {m: [] for m in pols}
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], 50)):
        sim = DispatchSim(js)
        pend = sim.reset()
        while pend:
            c = sim.candidates()
            if len(set(c)) > 1:
                lab, cost = oracle_label(sim)
                rows.append((i, len(sim.queue), lab, int(c[lab] != c[SPT]), cost[1] - cost[lab]))
                for m, p in pols.items():
                    a = p.act(sim)
                    choices[m].append(int(c[a] != c[SPT]) * (1 + int(c[a] == c[lab])))  # 0 SPT, 1 wrong dev, 2 oracle dev
            pend = sim.step(SPT)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, table=np.asarray(rows), cols=np.array(["stream", "q_len", "oracle", "deviates", "adv"]),
                        methods=np.array(list(choices)), choices=np.asarray([choices[m] for m in choices], np.int8))
    print("done states", name, flush=True)


def run_all():
    jobs = [["method", m] for m in ["FIFO", "SPT", "EDD", "HRRN", "Oracle-Rollout"] + online_ids()]
    jobs += [["headroom", n] for n in test_sets()] + [["states", n] for n in test_sets()]
    running, rcs = [], []
    while jobs or running:
        while jobs and len(running) < 18:
            running.append(subprocess.Popen([sys.executable, __file__, *jobs.pop(0)]))
        for p in list(running):
            if p.poll() is not None:
                rcs.append(p.returncode)
                running.remove(p)
        time.sleep(2)
    print("rc", rcs)


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    {"method": method, "headroom": headroom, "states": states, "all": run_all}[cmd](*args)
