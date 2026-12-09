"""Post-hoc P1 (protocol/POSTHOC_v1.1.md): evaluate saved checkpoints on the COMMON validation set
(normal val n=100 + mixed val n=102, namespace ns=2; never test streams).

  python scripts/posthoc_common_val.py eval <run_dir> <best|final>   # one model -> results/posthoc/
  python scripts/posthoc_common_val.py all [max_par]                 # all main_* runs, both checkpoints
Outputs are written once (refuses to overwrite).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "results" / "posthoc"


def eval_one(rd, ckpt):
    import torch
    torch.set_num_threads(1)
    from stable_baselines3 import DQN, PPO
    from dispatch import scenarios as S
    from dispatch.evaluate import evaluate
    from dispatch.features import Normalizer
    from dispatch.policies import SB3Policy, FixedRule
    from dispatch.runlog import code_version, write_new
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = S.load()
    if rd == "SPT":
        pol, rid, norm_name = FixedRule(1, "SPT"), "SPT", None
    else:
        rd = Path(rd)
        run = json.loads((rd / "run.json").read_text())
        assert run["status"] == "completed"
        model = (DQN if run["algo"] == "dqn" else PPO).load(rd / f"{ckpt}.zip", device="cpu")
        norm_name = run["normalizer"]
        pol, rid = SB3Policy(model, Normalizer.load(ROOT / "configs" / norm_name), run["run_id"]), run["run_id"]
    out = OUT / f"commonval_{rid}_{ckpt}.csv"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    rows = []
    for vs in ("normal", "mixed"):
        r, _ = evaluate(pol, S.validation_streams(cfg, vs), 0)
        for x in r:
            x.update(val_set=vs, run_id=rid, ckpt=ckpt)
        rows += r
    pd.DataFrame(rows).to_csv(out, index=False)
    write_new(out.with_suffix(".json"), dict(code_version=code_version(), run_id=rid, ckpt=ckpt,
                                              normalizer=norm_name, ns=2, n_rows=len(rows),
                                              finished=time.strftime("%Y-%m-%dT%H:%M:%S")))
    print("done", out.name)


def run_all(max_par):
    jobs = [("SPT", "fixed")]
    for rd in sorted((ROOT / "results" / "runs").glob("main_*")):
        for c in ("best", "final"):
            jobs.append((str(rd), c))
    jobs = [j for j in jobs if not (OUT / f"commonval_{Path(j[0]).name}_{j[1]}.csv").exists()]
    running = []
    while jobs or running:
        while jobs and len(running) < max_par:
            rd, c = jobs.pop(0)
            running.append(subprocess.Popen([sys.executable, __file__, "eval", rd, c]))
        time.sleep(1)
        running = [p for p in running if p.poll() is None]
    print("ALL DONE")


if __name__ == "__main__":
    if sys.argv[1] == "eval":
        eval_one(sys.argv[2], sys.argv[3])
    else:
        run_all(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
