"""E2 learning-rate selection per (algorithm, gamma) from the gtune runs (protocol v2, section 4).
Rule: lowest mean over seeds 100/101 of best validation mean waiting (common validation set);
ties -> v1 learning rate. Output: configs/v2/gamma_selected.json and analysis/v2/table_gamma_tuning.csv"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V1 = json.load(open(ROOT / "configs" / "selected_hp.json"))

rows = []
for rj in (ROOT / "results_v2" / "gtune").glob("*/run.json"):
    r = json.loads(rj.read_text())
    assert r["status"] == "completed", r["run_id"]
    rows.append(dict(algo=r["algo"], gamma=r["hyperparameters"]["gamma"], lr=r["hyperparameters"]["learning_rate"],
                     seed=r["seed"], best_val=r["best_val_mean_wait"], run_id=r["run_id"]))
d = pd.DataFrame(rows)
assert len(d) == 36, len(d)
g = d.groupby(["algo", "gamma", "lr"]).best_val.agg(["mean", "count"]).reset_index()
out = {}
for (al, ga), s in g.groupby(["algo", "gamma"]):
    m = s["mean"].min()
    win = s[s["mean"] <= m + 1e-12]
    v1lr = V1[al]["hp"]["learning_rate"]
    lr = v1lr if (win.lr == v1lr).any() else float(win.lr.iloc[0])
    out.setdefault(al, {})[str(ga)] = dict(learning_rate=lr, val_mean=float(m),
                                           grid={f"{x:g}": float(y) for x, y in zip(s.lr, s["mean"])})
(ROOT / "analysis" / "v2").mkdir(parents=True, exist_ok=True)
g.to_csv(ROOT / "analysis" / "v2" / "table_gamma_tuning.csv", index=False)
p = ROOT / "configs" / "v2" / "gamma_selected.json"
if p.exists():
    raise SystemExit(f"{p} exists (frozen)")
p.write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
