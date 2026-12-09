"""revision v2 (P0, audit item A2): recompute training budget counters of existing runs.

The original run.json fields `episodes` and `jobs_processed` count episodes *started* at reset
(including one unplayed reset before SB3's own reset, and the unfinished last episode).
This script derives completed counts WITHOUT re-training:

  * episodes_completed      = rows in monitor.monitor.csv (written by SB3 Monitor at episode end)
  * decisions_in_completed  = sum of episode lengths in the monitor file
  * jobs_in_completed       = sum of n_jobs of training streams k = 0 .. episodes_completed-1
                              (verified: after SB3 reseeds the sampler, played episodes use
                              streams k = 0, 1, 2, ... in order; stream 0 is also drawn once by the
                              unplayed manual reset)
  * gradient_updates        = SB3 `_n_updates` stored in final.zip

Original files are not modified. Output: analysis/v2/table_training_counters.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.workload import make_stream, NS_TRAIN  # noqa: E402


def n_updates(zip_path):
    from stable_baselines3.common.save_util import load_from_zip_file
    data, _, _ = load_from_zip_file(zip_path, load_data=True, device="cpu")
    return int(data.get("_n_updates", -1))


def main(prefixes=("main", "ctrlg1")):
    cfg = S.load()
    rows = []
    for pre in prefixes:
        for rd in sorted((ROOT / "results" / "runs").glob(f"{pre}_*")):
            r = json.loads((rd / "run.json").read_text())
            if r.get("status") != "completed":
                continue
            mon = pd.read_csv(rd / "monitor.monitor.csv", skiprows=1)
            e_done = len(mon)
            spec, scen_id = S.train_spec(cfg, r["regime"])
            base = r["seed"] * 1_000_000
            jobs_done = int(sum(make_stream(spec, NS_TRAIN, scen_id, base + k).n for k in range(e_done)))
            jobs_inprog = make_stream(spec, NS_TRAIN, scen_id, base + e_done).n
            rows.append(dict(
                run_id=r["run_id"], algo=r["algo"], regime=r["regime"], seed=r["seed"],
                decision_steps=r["decision_steps"],
                environment_resets_counted=r["episodes"],           # original counter (episodes started)
                episodes_completed=e_done,
                decisions_in_completed_episodes=int(mon["l"].sum()),
                decisions_in_unfinished_episode=int(r["decision_steps"] - mon["l"].sum()),
                jobs_generated_counted=r["jobs_processed"],          # original counter
                jobs_in_completed_episodes=jobs_done,
                jobs_in_unfinished_episode=jobs_inprog,
                gradient_updates=n_updates(rd / "final.zip"),
                wall_seconds=r["wall_seconds"], train_seconds_excl_eval=r["train_seconds_excl_eval"]))
    T = pd.DataFrame(rows)
    out = ROOT / "analysis" / "v2"
    out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "table_training_counters.csv", index=False)
    g = T[T.run_id.str.startswith("main_")].groupby(["algo", "regime"]).agg(
        decision_steps=("decision_steps", "mean"), episodes_counted=("environment_resets_counted", "mean"),
        episodes_completed=("episodes_completed", "mean"), jobs_counted=("jobs_generated_counted", "mean"),
        jobs_completed=("jobs_in_completed_episodes", "mean"), gradient_updates=("gradient_updates", "mean"),
        wall_s=("wall_seconds", "mean"), train_s=("train_seconds_excl_eval", "mean")).reset_index()
    g.to_csv(out / "table_training_cost_v2.csv", index=False)
    f = lambda v: f"{v:,.0f}".replace(",", "\\,")  # noqa: E731
    lines = ["\\begin{tabular}{llrrrrrr}", "\\toprule",
             "Algorithm & Regime & decision steps & episodes completed & jobs completed & gradient updates"
             " & wall [s] & train excl.\\ eval [s]\\\\", "\\midrule"]
    for _, r in g.sort_values(["algo", "regime"], ascending=[True, False]).iterrows():
        lines.append(f"{r.algo.upper()} & {r.regime.capitalize()} & {f(r.decision_steps)} & "
                     f"{f(r.episodes_completed)} & {f(r.jobs_completed)} & {f(r.gradient_updates)} & "
                     f"{r.wall_s:.0f} & {r.train_s:.0f}\\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    (out / "table_training_cost_v2.tex").write_text("\n".join(lines))
    # consistency: counted episodes = completed + 1 unplayed reset + (1 if an episode was unfinished)
    chk = T.environment_resets_counted - T.episodes_completed - 1 - (T.decisions_in_unfinished_episode > 0)
    print(g.round(1).to_string())
    print("counter identity holds for all runs:", bool((chk == 0).all()))


if __name__ == "__main__":
    main()
