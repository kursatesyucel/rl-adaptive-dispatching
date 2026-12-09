"""Final test evaluation of ONE method on ALL test streams (ns=3, shared across methods).
Run only after the protocol is frozen. Raw results are written once and never overwritten.

  python scripts/eval_test.py --fixed FIFO|SPT|EDD|RandomRule
  python scripts/eval_test.py --run results/runs/main_dqn_normal_s0 --ckpt best|final
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.evaluate import evaluate  # noqa: E402
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.policies import FixedRule, RandomRule, SB3Policy  # noqa: E402
from dispatch.runlog import code_version, package_versions, write_new  # noqa: E402
from dispatch.workload import NS_TEST, NS_PILOT  # noqa: E402
import os  # noqa: E402

# Smoke mode: exercise the pipeline WITHOUT touching test streams (pilot namespace, few streams).
SMOKE = os.environ.get("DISPATCH_SMOKE") == "1"
NS_EVAL = NS_PILOT if SMOKE else NS_TEST
RAW = Path(os.environ.get("DISPATCH_RAW", ROOT / "results" / "raw"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixed", type=str)
    ap.add_argument("--run", type=str)
    ap.add_argument("--ckpt", type=str, default="best")
    ap.add_argument("--random-seed", type=int, default=0)
    a = ap.parse_args()
    import torch
    torch.set_num_threads(1)

    meta = dict(code_version=code_version(), packages=package_versions(), ns=NS_EVAL, smoke=SMOKE,
                started=time.strftime("%Y-%m-%dT%H:%M:%S"))
    if a.fixed:
        pol = {"FIFO": FixedRule(0, "FIFO"), "SPT": FixedRule(1, "SPT"), "EDD": FixedRule(2, "EDD"),
               "RandomRule": RandomRule(a.random_seed)}[a.fixed]
        method_id = a.fixed if a.fixed != "RandomRule" else f"RandomRule_s{a.random_seed}"
        meta.update(method=a.fixed, kind="fixed", random_seed=a.random_seed)
        norm = None
    else:
        from stable_baselines3 import DQN, PPO
        rd = Path(a.run)
        run = json.loads((rd / "run.json").read_text())
        assert run["status"] == "completed", run["status"]
        cls = DQN if run["algo"] == "dqn" else PPO
        model = cls.load(rd / f"{a.ckpt}.zip", device="cpu")
        norm = Normalizer.load(ROOT / "configs" / run["normalizer"])
        pol = SB3Policy(model, norm, run["run_id"])
        method_id = f"{run['run_id']}_{a.ckpt}"
        meta.update(method=f"{run['algo'].upper()}-{run['regime'].capitalize()}", kind="learned",
                    run_id=run["run_id"], algo=run["algo"], regime=run["regime"], seed=run["seed"],
                    ckpt=a.ckpt, model_file=str(rd / f"{a.ckpt}.zip"))

    RAW.mkdir(parents=True, exist_ok=True)
    out_csv = RAW / f"test_{method_id}.csv"
    if out_csv.exists():
        raise SystemExit(f"exists, not overwriting: {out_csv}")
    cfg = S.load()
    sets = S.test_sets(cfg)
    rows, logs, clip = [], [], {}
    for si, (name, s) in enumerate(sets.items()):
        streams = S.streams(s["spec"], NS_EVAL, s["scen_id"], 6 if SMOKE else s["n"])
        log_dec = s["family"] == "main"
        r, dl = evaluate(pol, streams, s["scen_id"], log_decisions=log_dec)
        for x in r:
            x.update(scenario=name, family=s["family"], sweep_value=s["value"], method_id=method_id,
                     method=meta["method"])
        rows += r
        if log_dec:
            # analysis-only flag: was a burst active at decision time? (never part of the observation)
            bs = np.array([st.meta.get("burst_start", np.nan) for st in streams])
            bd = np.array([st.meta.get("burst_dur", np.nan) for st in streams])
            idx = dl[:, 0].astype(int)
            active = (dl[:, 1] >= bs[idx]) & (dl[:, 1] < bs[idx] + bd[idx])
            logs.append(np.column_stack([np.full(len(dl), si), dl, active]))
        if norm is not None and log_dec:
            X = []
            for st in streams[:20]:
                from dispatch.sim import DispatchSim
                sim = DispatchSim(st)
                pend = sim.reset()
                while pend:
                    X.append(raw_features(sim))
                    pend = sim.step(pol.act(sim))
            clip[name] = norm.clip_fraction(np.asarray(X)).tolist()
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    if logs:
        np.savez_compressed(RAW / f"decisions_{method_id}.npz",
                            log=np.concatenate(logs),
                            columns=np.array(["scen_idx", "stream_idx", "t", "q_len", "n_distinct",
                                              "action", "burst_active"]),
                            scenarios=np.array(list(sets)))
    meta.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), n_rows=len(rows), clip_fraction=clip,
                stream_ids={k: dict(ns=NS_EVAL, scen_id=v["scen_id"], n=v["n"]) for k, v in sets.items()})
    write_new(RAW / f"test_{method_id}.json", meta)
    print("done", method_id, len(rows))


if __name__ == "__main__":
    main()
