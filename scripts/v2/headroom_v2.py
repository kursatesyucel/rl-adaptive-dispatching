"""H2 headroom quantities on the v2 evaluation sets (protocol v2, Amendment 1).
Per stream: W_SPT; W_exact = optimum over all rule-switching sequences (DP, node budget per stream;
unsolved streams recorded, not dropped); W_LB = preemptive-SRPT lower bound for ANY non-preemptive
policy. (Oracle-Rollout values come from eval_v2.py.)  Run in parallel by scenario:
  python scripts/v2/headroom_v2.py <scenario> | all
Output: results_v2/raw/headroom/<scenario>.csv"""
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1  # noqa: E402
from dispatch import scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import exact_oracle, srpt_lower_bound  # noqa: E402
from dispatch.sim import run_policy, SPT  # noqa: E402

NODE_BUDGET = 100_000
OUT = ROOT / "results_v2" / "raw" / "headroom"


def one(name):
    out = OUT / f"{name}.csv"
    if out.exists():
        return
    s = SV.eval_sets(SV.load(), ("test", "noise_test", "small"))[name]
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        spt = run_policy(js, lambda sim: SPT)
        t0 = time.perf_counter()
        try:
            W, nodes = exact_oracle(js, max_nodes=NODE_BUDGET)
            ok = True
        except RuntimeError:
            W, nodes, ok = float("nan"), NODE_BUDGET, False
        rows.append(dict(scenario=name, family=s["family"], stream_idx=i, n_jobs=js.n,
                         n_decisions=spt.n_decisions, W_spt=spt.wait_integral, W_exact=W, exact_solved=ok,
                         nodes=nodes, exact_s=time.perf_counter() - t0, W_lb_srpt=srpt_lower_bound(js)))
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("done", name, flush=True)


if __name__ == "__main__":
    if sys.argv[1] != "all":
        one(sys.argv[1])
    else:
        names = list(SV.eval_sets(SV.load(), ("test", "noise_test", "small")))
        procs = [subprocess.Popen([sys.executable, __file__, n]) for n in names]
        print("rc", [p.wait() for p in procs])
