"""Train one learned configuration (DQN/PPO x Normal/Mixed x seed).

Checkpoint rule (fixed before main runs): every --eval-freq decision steps the greedy policy is
evaluated on the run's OWN regime validation set (ns=2); the checkpoint with lowest mean waiting
is kept as best.zip; final.zip is also saved (sensitivity analysis).
Resume policy: runs take minutes, so an interrupted run is marked 'incomplete' and re-run from
scratch under a new attempt id; its directory is kept (never overwritten).

Example:
  python scripts/train.py --algo dqn --regime normal --seed 0 --steps 300000 --tag main
"""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.env import DispatchEnv, StreamSampler  # noqa: E402
from dispatch.evaluate import evaluate  # noqa: E402
from dispatch.features import Normalizer  # noqa: E402
from dispatch.policies import SB3Policy  # noqa: E402
from dispatch.runlog import code_version, package_versions, update_json  # noqa: E402
from dispatch.workload import NS_TRAIN  # noqa: E402

DEFAULT_HP = {
    "dqn": dict(learning_rate=5e-4, buffer_size=100_000, learning_starts=5_000, batch_size=64,
                gamma=0.99, train_freq=4, gradient_steps=1, target_update_interval=2_000,
                exploration_fraction=0.2, exploration_final_eps=0.05, net_arch=[64, 64]),
    "ppo": dict(learning_rate=3e-4, n_steps=2048, batch_size=64, n_epochs=10, gamma=0.99,
                gae_lambda=0.95, clip_range=0.2, ent_coef=0.01, net_arch=[64, 64]),
}


def build_model(algo, env, hp, seed):
    import torch
    from stable_baselines3 import DQN, PPO
    hp = dict(hp)
    net = hp.pop("net_arch")
    if algo == "dqn":
        return DQN("MlpPolicy", env, seed=seed, verbose=0, device="cpu",
                   policy_kwargs=dict(net_arch=net), **hp)
    return PPO("MlpPolicy", env, seed=seed, verbose=0, device="cpu",
               policy_kwargs=dict(net_arch=dict(pi=net, vf=net), activation_fn=torch.nn.Tanh), **hp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--algo", choices=["dqn", "ppo"], required=True)
    ap.add_argument("--regime", choices=["normal", "mixed", "noisy"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--steps", type=int, default=300_000)
    ap.add_argument("--eval-freq", type=int, default=10_000)
    ap.add_argument("--val-n", type=int, default=0, help="0 = full validation set")
    ap.add_argument("--hp", type=str, default="{}", help="JSON overrides of DEFAULT_HP")
    ap.add_argument("--reward-scale", type=float, default=5.0)
    ap.add_argument("--tag", type=str, default="pilot")
    ap.add_argument("--out", type=str, default=str(ROOT / "results" / "runs"))
    # revision v2 options (defaults reproduce v1 behaviour)
    ap.add_argument("--v2", action="store_true", help="use configs/v2/scenarios_v2.yaml")
    ap.add_argument("--normalizer", type=str, default="", help="path; default configs/normalizer_<regime>.json")
    ap.add_argument("--val", type=str, default="", help="validation set name; default = own regime")
    ap.add_argument("--keep-ckpts", action="store_true", help="save a checkpoint at every evaluation")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(1)
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.monitor import Monitor

    hp = dict(DEFAULT_HP[a.algo])
    hp.update(json.loads(a.hp))
    base_id = f"{a.tag}_{a.algo}_{a.regime}_s{a.seed}"
    out_root = Path(a.out)
    attempt = 0
    while (out_root / (f"{base_id}" + (f"_a{attempt}" if attempt else ""))).exists():
        prev = out_root / (f"{base_id}" + (f"_a{attempt}" if attempt else ""))
        st = json.loads((prev / "run.json").read_text()).get("status") if (prev / "run.json").exists() else None
        if st == "completed":
            print("already completed:", prev)
            return
        update_json(prev / "run.json", status="incomplete" if st == "running" else st)
        attempt += 1
    run_id = base_id + (f"_a{attempt}" if attempt else "")
    rd = out_root / run_id
    rd.mkdir(parents=True)

    if a.v2:
        from dispatch import scenarios_v2 as SV
        cfg = SV.load()
        spec, scen_id = SV.train_spec(cfg, a.regime)
        val_name = a.val or a.regime
        val = SV.validation_streams(cfg, val_name)
    else:
        cfg = S.load()
        spec, scen_id = S.train_spec(cfg, a.regime)
        val_name = a.val or a.regime
        val = S.validation_streams(cfg, val_name)
    norm_path = Path(a.normalizer) if a.normalizer else ROOT / "configs" / f"normalizer_{a.regime}.json"
    norm = Normalizer.load(norm_path)
    if a.val_n:
        val = val[: a.val_n]
    meta = dict(run_id=run_id, status="running", code_version=code_version(),
                packages=package_versions(), algo=a.algo, regime=a.regime, seed=a.seed,
                hyperparameters=hp, reward_scale=a.reward_scale, train_steps=a.steps,
                eval_freq=a.eval_freq, workload=spec, train_scen_id=scen_id, train_ns=NS_TRAIN,
                normalizer=norm_path.name if not a.normalizer else str(norm_path.relative_to(ROOT)).replace("\\", "/"),
                validation_set=f"{val_name} ns=2 n={len(val)}", config="v2" if a.v2 else "v1",
                tag=a.tag, started=time.strftime("%Y-%m-%dT%H:%M:%S"))
    update_json(rd / "run.json", **meta)

    base_env = DispatchEnv(StreamSampler(spec, NS_TRAIN, scen_id, a.seed), norm, a.reward_scale)
    env = Monitor(base_env, str(rd / "monitor"))
    env.reset(seed=a.seed)

    curve = []

    class ValCB(BaseCallback):
        def __init__(self):
            super().__init__()
            self.best = np.inf
            self.t_eval = 0.0

        def _on_step(self):
            if self.num_timesteps % a.eval_freq == 0:
                t0 = time.perf_counter()
                rows, _ = evaluate(SB3Policy(self.model, norm, "x"), val, 0)
                mw = float(np.mean([r["mean_wait"] for r in rows]))
                frac = np.sum([[r["n_fifo"], r["n_spt"], r["n_edd"]] for r in rows], 0)
                frac = (frac / max(frac.sum(), 1)).tolist()
                self.model.policy.set_training_mode(True)
                self.t_eval += time.perf_counter() - t0
                curve.append(dict(step=self.num_timesteps, val_mean_wait=mw, rule_frac=frac,
                                  wall=time.perf_counter() - t_start))
                if a.keep_ckpts:
                    (rd / "ckpt").mkdir(exist_ok=True)
                    self.model.save(rd / "ckpt" / f"step_{self.num_timesteps:07d}.zip")
                if mw < self.best:
                    self.best = mw
                    self.model.save(rd / "best.zip")
                    curve[-1]["best"] = True
                with open(rd / "val_curve.json", "w") as fh:
                    json.dump(curve, fh)
            return True

    cb = ValCB()
    t_start = time.perf_counter()
    try:
        model = build_model(a.algo, env, hp, a.seed)
        model.learn(total_timesteps=a.steps, callback=cb)
        model.save(rd / "final.zip")
        wall = time.perf_counter() - t_start
        best = min(curve, key=lambda c: c["val_mean_wait"]) if curve else None
        update_json(rd / "run.json", status="completed", wall_seconds=wall,
                    eval_seconds=cb.t_eval, train_seconds_excl_eval=wall - cb.t_eval,
                    decision_steps=int(model.num_timesteps), episodes=base_env.total_episodes,
                    jobs_processed=base_env.total_jobs, skipped_streams=base_env.skipped_streams,
                    counters_v2=base_env.counters, gradient_updates=int(getattr(model, "_n_updates", -1)),
                    decisions_by_component=base_env.component_decisions,
                    best_step=best["step"] if best else None,
                    best_val_mean_wait=best["val_mean_wait"] if best else None,
                    model_files=["best.zip", "final.zip"],
                    finished=time.strftime("%Y-%m-%dT%H:%M:%S"))
        print(run_id, "done", f"{wall:.0f}s", "best", best)
    except Exception:
        update_json(rd / "run.json", status="failed", error=traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
