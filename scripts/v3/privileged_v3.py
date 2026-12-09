"""Protocol v3 A6 (post-hoc diagnostic, no selection): privileged-information references on the v2 noise test sets.
Per stream: SPT-True (rules see true p, no future), Oracle-Rollout-True (candidates and SPT continuation on true p,
clairvoyant), Exact-True (DP over rule sequences with candidates on true p, budget 1e5). The '-Est' counterparts are
the stored v2 results (test_SPT, test_Oracle-Rollout, headroom W_exact). Due dates are unchanged (set from estimates).
  python scripts/v3/privileged_v3.py <scenario>|all     -> results_v3/raw/privileged/<scenario>.csv"""
import subprocess, sys, time
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1, scenarios_v2 as SV  # noqa: E402
from dispatch.baselines_v2 import RolloutOracle, exact_oracle  # noqa: E402
from dispatch.oracles_v3 import true_information  # noqa: E402
from dispatch.sim import SPT, run_policy  # noqa: E402
OUT = ROOT / "results_v3" / "raw" / "privileged"

def one(name):
    out = OUT / f"{name}.csv"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    s = SV.eval_sets(SV.load(), ("noise_test",))[name]
    rows = []
    for i, js in enumerate(S1.streams(s["spec"], s["ns"], s["scen_id"], s["n"])):
        jt = true_information(js)
        spt_t = run_policy(jt, lambda sim: SPT)
        ro_t = run_policy(jt, RolloutOracle())
        t0 = time.perf_counter()
        try:
            W, nodes = exact_oracle(jt, max_nodes=100_000); ok = True
        except RuntimeError:
            W, nodes, ok = float("nan"), 100_000, False
        rows.append(dict(scenario=name, stream_idx=i, n_jobs=js.n, W_spt_true=spt_t.wait_integral,
                         W_rollout_true=ro_t.wait_integral, W_exact_true=W, exact_true_solved=ok, nodes=nodes,
                         exact_s=time.perf_counter() - t0))
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("done", name, flush=True)

if __name__ == "__main__":
    if sys.argv[1] != "all":
        one(sys.argv[1])
    else:
        names = list(SV.eval_sets(SV.load(), ("noise_test",)))
        print("rc", [p.wait() for p in [subprocess.Popen([sys.executable, __file__, n]) for n in names]])
