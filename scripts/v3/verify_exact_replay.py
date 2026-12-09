"""v3: re-solve a sample of solved v2 test streams with the independent DP (oracles_v3), replay the returned
rule sequence in a fresh simulator and compare with the stored v2 value. Output: analysis/v3/exact_replay_check.csv"""
import sys, time
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S1, scenarios_v2 as SV
from dispatch.oracles_v3 import exact_oracle_policy, replay
from dispatch.workload import make_stream

K = int(sys.argv[1]) if len(sys.argv) > 1 else 10
sets = SV.eval_sets(SV.load(), ("test", "noise_test", "small"))
rows = []
for name, s in sets.items():
    h = pd.read_csv(ROOT / "results_v2" / "raw" / "headroom" / f"{name}.csv")
    for _, r in h[h.exact_solved].head(K).iterrows():
        js = make_stream(s["spec"], s["ns"], s["scen_id"], int(r.stream_idx))
        t0 = time.perf_counter()
        W, nodes, pol = exact_oracle_policy(js, max_nodes=100_000)
        Wr = replay(js, pol).wait_integral
        rows.append(dict(scenario=name, stream_idx=int(r.stream_idx), W_v2=r.W_exact, W_v3=W, W_replay=Wr,
                         nodes_v2=int(r.nodes), nodes_v3=nodes, abs_diff=max(abs(W - r.W_exact), abs(Wr - W)),
                         sec=time.perf_counter() - t0))
d = pd.DataFrame(rows)
out = ROOT / "analysis" / "v3" / "exact_replay_check.csv"
d.to_csv(out, index=False)
print(len(d), "streams; max abs diff", d.abs_diff.max(), "; nodes equal:", (d.nodes_v2 == d.nodes_v3).all())
