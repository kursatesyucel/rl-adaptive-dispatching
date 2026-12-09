"""Build and run job queues with bounded parallelism (default 14 concurrent jobs).

  python scripts/run_queue.py hpsearch            # 48 short runs (configs/hp_grid.yaml)
  python scripts/run_queue.py main                # 20 main runs (needs configs/selected_hp.json)
train.py itself skips already-completed runs and re-runs incomplete ones under a new attempt id,
so re-invoking a queue after an interruption resumes it.
"""
import itertools
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def hp_jobs():
    g = yaml.safe_load(open(ROOT / "configs" / "hp_grid.yaml"))
    jobs = []
    for algo in ("dqn", "ppo"):
        keys = list(g[algo])
        for ci, vals in enumerate(itertools.product(*[g[algo][k] for k in keys])):
            hp = dict(zip(keys, vals))
            for reg in g["regimes"]:
                for s in g["seeds"]:
                    jobs.append(dict(tag=f"hp{ci}", algo=algo, regime=reg, seed=s, hp=hp,
                                     steps=g["budget_steps"], eval_freq=g["eval_freq"]))
    return jobs


def main_jobs():
    g = yaml.safe_load(open(ROOT / "configs" / "hp_grid.yaml"))
    sel = json.load(open(ROOT / "configs" / "selected_hp.json"))
    return [dict(tag="main", algo=algo, regime=reg, seed=s, hp=sel[algo]["hp"],
                 steps=g["main"]["budget_steps"], eval_freq=g["main"]["eval_freq"])
            for algo in ("dqn", "ppo") for reg in ("normal", "mixed") for s in g["main"]["seeds"]]


def ctrlg1_jobs():
    """Post-hoc control (protocol/POSTHOC_v1.1.md P2): gamma=1.0, Normal regime, seeds 0-4."""
    g = yaml.safe_load(open(ROOT / "configs" / "hp_grid.yaml"))
    sel = json.load(open(ROOT / "configs" / "selected_hp.json"))
    return [dict(tag="ctrlg1", algo=algo, regime="normal", seed=s, hp={**sel[algo]["hp"], "gamma": 1.0},
                 steps=g["main"]["budget_steps"], eval_freq=g["main"]["eval_freq"])
            for algo in ("dqn", "ppo") for s in g["main"]["seeds"]]


def run(jobs, max_par=14):
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    pending, running, failed = list(jobs), [], []
    while pending or running:
        while pending and len(running) < max_par:
            j = pending.pop(0)
            name = f"{j['tag']}_{j['algo']}_{j['regime']}_s{j['seed']}"
            cmd = [PY, str(ROOT / "scripts" / "train.py"), "--algo", j["algo"], "--regime", j["regime"],
                   "--seed", str(j["seed"]), "--steps", str(j["steps"]), "--eval-freq", str(j["eval_freq"]),
                   "--tag", j["tag"], "--hp", json.dumps(j["hp"])]
            fh = open(logs / f"{name}.log", "a")
            running.append((name, subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT), fh))
            print(time.strftime("%H:%M:%S"), "start", name, flush=True)
        time.sleep(2)
        for r in list(running):
            if r[1].poll() is not None:
                r[2].close()
                running.remove(r)
                st = "ok" if r[1].returncode == 0 else f"FAILED rc={r[1].returncode}"
                if r[1].returncode != 0:
                    failed.append(r[0])
                print(time.strftime("%H:%M:%S"), st, r[0], f"({len(pending)} pending, {len(running)} running)", flush=True)
    print("QUEUE DONE; failed:", failed, flush=True)


if __name__ == "__main__":
    which = sys.argv[1]
    jobs = {"hpsearch": hp_jobs, "main": main_jobs, "ctrlg1": ctrlg1_jobs}[which]()
    print(len(jobs), "jobs", flush=True)
    run(jobs, int(sys.argv[2]) if len(sys.argv) > 2 else 14)
