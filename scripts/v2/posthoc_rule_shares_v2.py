"""POST-HOC (not in EXPERIMENTAL_PROTOCOL_V2): rule shares at distinguishing decisions (>=2 distinct jobs),
v2 test set, ten main scenarios (decision logs are written for these only), best-validation checkpoints, pooled over seeds; Oracle-Rollout
for comparison. Action ids: 0 FIFO, 1 SPT, 2 EDD. Writes analysis/v2/posthoc_rule_shares_v2.csv."""
import glob, re
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results_v2" / "raw"
groups = {}
for f in sorted(glob.glob(str(RAW / "decisions_*_best.npz"))):
    m = re.match(r"decisions_(e1|e2g\d+|e5)_(dqn|ppo)_(\w+?)_s\d+_best", Path(f).name)
    if not m:
        continue
    exp, algo, reg = m.groups()
    name = f"{algo.upper()}-{reg.capitalize()}" if exp in ("e1", "e5") else f"{algo.upper()}-{exp}"
    groups.setdefault(name, []).append(f)
groups["Oracle-Rollout"] = [str(RAW / "decisions_Oracle-Rollout.npz")]
rows = []
for name, files in groups.items():
    for f in files:
        d = np.load(f)
        L, sc = d["log"], d["scenarios"]
        for setname, sel in (("main", lambda s: "-s" not in s),):  # decision logs cover the main scenarios only
            idx = [i for i, s in enumerate(sc) if sel(str(s))]
            m = np.isin(L[:, 0], idx) & (L[:, 4] >= 2)
            a = L[m, 5].astype(int)
            rows.append(dict(method=name, set=setname, n=len(a), FIFO=(a == 0).sum(), SPT=(a == 1).sum(), EDD=(a == 2).sum()))
T = pd.DataFrame(rows).groupby(["method", "set"], as_index=False).sum()
for r in ("FIFO", "SPT", "EDD"):
    T[r + "_share"] = T[r] / T.n
T.to_csv(ROOT / "analysis" / "v2" / "posthoc_rule_shares_v2.csv", index=False)
print(T[["method", "set", "n", "FIFO_share", "SPT_share", "EDD_share"]].to_string(index=False))
