"""E4 (protocol v2, section 5): exact optimum of rule switching on small instances vs Oracle-Rollout and SPT.
Streams: ns=11, scenario S-hi (T_arr=40, rho=0.95), 200 streams. Exhaustive search over all distinct
rule choices (exact_oracle); instances exceeding the node budget are recorded as such, not dropped.
Output: results_v2/raw/exact_oracle_small.csv"""
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1  # noqa: E402
from dispatch import scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import RolloutOracle, exact_oracle  # noqa: E402
from dispatch.sim import run_policy, SPT  # noqa: E402

if __name__ == "__main__":
    out = ROOT / "results_v2" / "raw" / "exact_oracle_small.csv"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    s = SV.eval_sets(SV.load(), ("small",))["S-hi"]
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        spt = run_policy(js, lambda sim: SPT)
        ro = run_policy(js, RolloutOracle())
        t0 = time.perf_counter()
        try:
            W, nodes = exact_oracle(js, max_nodes=3_000_000)
            ok = True
        except RuntimeError:
            W, nodes, ok = float("nan"), 3_000_000, False
        rows.append(dict(stream_idx=i, n_jobs=js.n, n_decisions=spt.n_decisions, W_spt=spt.wait_integral,
                         W_rollout=ro.wait_integral, W_exact=W, exact_solved=ok, nodes=nodes,
                         exact_seconds=time.perf_counter() - t0))
    out.parent.mkdir(parents=True, exist_ok=True)
    d = pd.DataFrame(rows)
    d.to_csv(out, index=False)
    sv = d[d.exact_solved]
    print(f"solved {len(sv)}/{len(d)}; decisions median {d.n_decisions.median():.0f} max {d.n_decisions.max()}")
    print("total W: SPT %.2f rollout %.2f exact %.2f" % (sv.W_spt.sum(), sv.W_rollout.sum(), sv.W_exact.sum()))
    print("streams where rollout > exact:", int((sv.W_rollout > sv.W_exact + 1e-9).sum()),
          "; where exact < SPT:", int((sv.W_exact < sv.W_spt - 1e-9).sum()))
