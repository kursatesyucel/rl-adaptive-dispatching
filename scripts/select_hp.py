"""Select one hyperparameter configuration per algorithm from the HP search (validation only).
Score = mean over (regime, seed) of best_val_mean_wait / SPT_val_mean_wait(regime). Lower is better.
Writes configs/selected_hp.json (refuses to overwrite) and results/hpsearch_summary.csv."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.evaluate import evaluate  # noqa: E402
from dispatch.policies import FixedRule  # noqa: E402

cfg = S.load()
spt = {}
for reg in ("normal", "mixed"):
    rows, _ = evaluate(FixedRule(1, "SPT"), S.validation_streams(cfg, reg))
    spt[reg] = float(np.mean([r["mean_wait"] for r in rows]))

recs = []
for f in sorted((ROOT / "results" / "runs").glob("hp*/run.json")):
    r = json.loads(f.read_text())
    if r.get("status") != "completed":
        print("skip (not completed):", r["run_id"], r.get("status"))
        continue
    recs.append(dict(run_id=r["run_id"], algo=r["algo"], cand=r["tag"], regime=r["regime"],
                     seed=r["seed"], hp=json.dumps(r["hyperparameters"], sort_keys=True),
                     best_val=r["best_val_mean_wait"], ratio=r["best_val_mean_wait"] / spt[r["regime"]],
                     best_step=r["best_step"], wall=r["wall_seconds"]))
df = pd.DataFrame(recs)
summ = df.groupby(["algo", "cand", "hp"]).agg(score=("ratio", "mean"), n=("ratio", "size"),
                                              ratio_sd=("ratio", "std"), wall=("wall", "mean")).reset_index()
pd.set_option("display.width", 250, "display.max_colwidth", 200)
print("SPT validation means:", spt)
print(summ.sort_values(["algo", "score"]).to_string(index=False))
out_csv = ROOT / "results" / "hpsearch_summary.csv"
df.to_csv(ROOT / "results" / "hpsearch_runs.csv", index=False)
summ.to_csv(out_csv, index=False)

sel = {}
for algo, g in summ.groupby("algo"):
    assert (g["n"] == 4).all(), f"incomplete HP search for {algo}"
    best = g.sort_values("score").iloc[0]
    sel[algo] = dict(candidate=best["cand"], hp=json.loads(best["hp"]), val_score=float(best["score"]))
sel["_meta"] = dict(spt_val=spt, rule="min mean(best_val/SPT_val) over 2 regimes x 2 seeds")
out = ROOT / "configs" / "selected_hp.json"
if out.exists():
    raise SystemExit(f"{out} exists — selection is frozen")
out.write_text(json.dumps(sel, indent=1))
print("selected:", json.dumps(sel, indent=1))
