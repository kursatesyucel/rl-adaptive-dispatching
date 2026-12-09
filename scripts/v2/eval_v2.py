"""v2 test evaluation of ONE method on all v2 evaluation sets (protocol v2, section 7).
Streams: ns=10 (test, noise_test); 200 per scenario; shared by all methods (paired design).
Raw results are written once to results_v2/raw and never overwritten.

  python scripts/v2/eval_v2.py --fixed FIFO|SPT|EDD|RandomRule [--random-seed k]
  python scripts/v2/eval_v2.py --baseline Tabular|HRRN|AgingSPT|Oracle-Rollout
  python scripts/v2/eval_v2.py --run results_v2/runs/<run_id> --ckpt best|final
Smoke mode (DISPATCH_SMOKE=1): pilot namespace (4), 4 streams per scenario, output to results_v2/smoke.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1  # noqa: E402
from dispatch import scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import JobRule, RolloutOracle, TabularSelector  # noqa: E402
from dispatch.evaluate import evaluate  # noqa: E402
from dispatch.features import Normalizer  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.policies import FixedRule, RandomRule, SB3Policy  # noqa: E402
from dispatch.runlog import code_version, package_versions, write_new  # noqa: E402
from dispatch.sim import DispatchSim  # noqa: E402
from dispatch.workload import NS_PILOT  # noqa: E402

SMOKE = os.environ.get("DISPATCH_SMOKE") == "1"
RAW = ROOT / "results_v2" / ("smoke" if SMOKE else "raw")
TUNED = ROOT / "configs" / "v2" / "baselines_tuned.json"


class RulePolicy:
    """Adapter: callable sim -> rule index, with the reset/act interface used by evaluate()."""

    def __init__(self, f, name):
        self.f, self.name = f, name

    def reset(self, idx, scen_id):
        pass

    def act(self, sim):
        return int(self.f(sim))


def eval_job_rule(rule, streams):
    rows = []
    for idx, js in enumerate(streams):
        sim = DispatchSim(js)
        pending = sim.reset()
        t_inf = 0.0
        while pending:
            t0 = time.perf_counter()
            j = rule.pick(sim)
            t_inf += time.perf_counter() - t0
            pending = sim.step_job(j)
        m = episode_metrics(sim)
        m.update(stream_idx=idx, n_fifo=-1, n_spt=-1, n_edd=-1,
                 infer_s_per_decision=t_inf / max(1, sim.n_decisions))
        m.update({f"meta_{k}": v for k, v in js.meta.items() if isinstance(v, (int, float, str))})
        rows.append(m)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixed")
    ap.add_argument("--baseline")
    ap.add_argument("--run")
    ap.add_argument("--ckpt", default="best")
    ap.add_argument("--random-seed", type=int, default=0)
    ap.add_argument("--families", default="test,noise_test")
    a = ap.parse_args()
    import torch
    torch.set_num_threads(1)
    meta = dict(code_version=code_version(), packages=package_versions(), smoke=SMOKE,
                started=time.strftime("%Y-%m-%dT%H:%M:%S"))
    job_rule = None
    if a.fixed:
        pol = {"FIFO": FixedRule(0, "FIFO"), "SPT": FixedRule(1, "SPT"), "EDD": FixedRule(2, "EDD"),
               "RandomRule": RandomRule(a.random_seed)}[a.fixed]
        method_id = a.fixed if a.fixed != "RandomRule" else f"RandomRule_s{a.random_seed}"
        meta.update(method=a.fixed, kind="fixed")
    elif a.baseline:
        tuned = json.loads(TUNED.read_text())
        method_id = a.baseline
        if a.baseline == "Tabular":
            pol = RulePolicy(TabularSelector(tuned["Tabular"]["table"]), "Tabular")
        elif a.baseline == "Oracle-Rollout":
            pol = RulePolicy(RolloutOracle(), "Oracle-Rollout")
        elif a.baseline == "HRRN":
            job_rule = JobRule("hrrn")
        elif a.baseline == "AgingSPT":
            job_rule = JobRule("aging", tuned["AgingSPT"]["alpha"])
        else:
            raise SystemExit(a.baseline)
        meta.update(method=a.baseline, kind="baseline", tuned=tuned.get(a.baseline))
    else:
        from stable_baselines3 import DQN, PPO
        rd = Path(a.run)
        run = json.loads((rd / "run.json").read_text())
        assert run["status"] == "completed", run["status"]
        model = (DQN if run["algo"] == "dqn" else PPO).load(rd / f"{a.ckpt}.zip", device="cpu")
        norm = Normalizer.load(ROOT / run["normalizer"])
        pol = SB3Policy(model, norm, run["run_id"])
        method_id = f"{run['run_id']}_{a.ckpt}"
        meta.update(method=f"{run['algo'].upper()}-{run['regime'].capitalize()}", kind="learned",
                    run_id=run["run_id"], tag=run["tag"], algo=run["algo"], regime=run["regime"],
                    seed=run["seed"], gamma=run["hyperparameters"]["gamma"], ckpt=a.ckpt)
    RAW.mkdir(parents=True, exist_ok=True)
    out_csv = RAW / f"test_{method_id}.csv"
    if out_csv.exists():
        raise SystemExit(f"exists, not overwriting: {out_csv}")
    sets = SV.eval_sets(SV.load(), tuple(a.families.split(",")))
    rows, logs = [], []
    for si, (name, s) in enumerate(sets.items()):
        ns = NS_PILOT if SMOKE else s["ns"]
        streams = S1.streams(s["spec"], ns, s["scen_id"], 4 if SMOKE else s["n"])
        if job_rule is not None:
            r = eval_job_rule(job_rule, streams)
        else:
            log = s["family"] == "test"
            r, dl = evaluate(pol, streams, s["scen_id"], log_decisions=log)
            if log:
                logs.append(np.column_stack([np.full(len(dl), si), dl]))
        for x in r:
            x.update(scenario=name, family=s["family"], method_id=method_id, method=meta["method"])
        rows += r
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    if logs:
        np.savez_compressed(RAW / f"decisions_{method_id}.npz", log=np.concatenate(logs),
                            columns=np.array(["scen_idx", "stream_idx", "t", "q_len", "n_distinct", "action"]),
                            scenarios=np.array(list(sets)))
    meta.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), n_rows=len(rows),
                stream_ids={k: dict(ns=v["ns"], scen_id=v["scen_id"], n=v["n"]) for k, v in sets.items()})
    write_new(RAW / f"test_{method_id}.json", meta)
    print("done", method_id, len(rows))


if __name__ == "__main__":
    main()
