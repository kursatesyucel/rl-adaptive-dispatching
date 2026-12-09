"""Phase-3 workload pilot: fixed rules on PILOT-namespace streams (ns=4), never test streams.
Checks jobs/episode, decisions/episode, load, miss rates, rule gaps, and timing."""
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
from dispatch.policies import FixedRule, RandomRule  # noqa: E402
from dispatch.workload import make_stream, NS_PILOT  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
cfg = S.load()
sets = {k: v for k, v in S.test_sets(cfg, include_sweeps=False).items()}
pols = [FixedRule(0, "FIFO"), FixedRule(1, "SPT"), FixedRule(2, "EDD"), RandomRule(0)]
rows = []
t0 = time.perf_counter()
for name, s in sets.items():
    streams = [make_stream(s["spec"], NS_PILOT, s["scen_id"], i) for i in range(N)]
    for pol in pols:
        r, _ = evaluate(pol, streams, s["scen_id"])
        for x in r:
            x.update(scenario=name, method=pol.name)
        rows += r
el = time.perf_counter() - t0
df = pd.DataFrame(rows)
agg = df.groupby(["scenario", "method"])[["n_jobs", "n_decisions", "mean_wait", "p95_wait",
                                          "miss_rate", "mean_tardiness", "max_queue"]].mean()
pd.set_option("display.width", 200)
print(agg.round(2).to_string())
tot_dec = df["n_decisions"].sum()
print(f"\nsim time {el:.1f}s for {len(df)} episodes, {tot_dec} decisions -> "
      f"{1e6 * el / max(tot_dec, 1):.1f} us/decision (incl. setup)")
out = ROOT / "results" / "pilot"
out.mkdir(parents=True, exist_ok=True)
df.to_csv(out / f"pilot_workload_N{N}.csv", index=False)
