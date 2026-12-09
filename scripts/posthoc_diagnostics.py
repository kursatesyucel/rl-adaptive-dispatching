"""Post-hoc diagnostics for the revision (no learning, no test streams; pilot namespace ns=4).

(a) W_pre / W_total: share of total waiting accrued before the first agent decision (reward item 3).
(b) EDD agreement (item 8): at decision epochs of an SPT trajectory, does EDD pick the same job as
    SPT, as FIFO, as both, or as neither? Computed for the actual due-date model k_i ~ U[2,6] and, for
    contrast, for due dates rebuilt with a constant k (k_i = 4 for all jobs) on the same streams.

  python scripts/posthoc_diagnostics.py  -> analysis/posthoc/diagnostics.json
"""
import copy
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.sim import DispatchSim, FIFO, SPT, EDD  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.workload import make_stream, NS_PILOT  # noqa: E402

OUT = ROOT / "analysis" / "posthoc"
OUT.mkdir(parents=True, exist_ok=True)
cfg = S.load()
N = 200
SCEN = 900  # pilot-namespace scenario id reserved for this diagnostic

res = {"namespace": "pilot ns=4", "n_streams": N}
spec, _ = S.train_spec(cfg, "normal")
fr, cnt = [], {"both": 0, "spt_only": 0, "fifo_only": 0, "neither": 0}
cnt_k = dict(cnt)
for i in range(N):
    js = make_stream(spec, NS_PILOT, SCEN, i)
    for kconst in (None, 4.0):
        st = js if kconst is None else copy.deepcopy(js)
        if kconst is not None:
            st.due = st.arrival + kconst * st.processing
        sim = DispatchSim(st)
        pend = sim.reset()
        w_pre = sim.wait_integral
        c = cnt if kconst is None else cnt_k
        while pend:
            f, s, e = sim.candidates()
            key = ("both" if (e == s and e == f) else "spt_only" if e == s else "fifo_only" if e == f
                   else "neither")
            # only epochs where FIFO and SPT disagree are informative about interpolation
            if f != s:
                c[key] += 1
            pend = sim.step(SPT)
        if kconst is None:
            fr.append(w_pre / episode_metrics(sim)["total_wait"])
fr = np.array(fr)
res["w_pre_share_SPT_normal"] = dict(mean=float(fr.mean()), median=float(np.median(fr)), max=float(fr.max()),
                                     frac_positive=float((fr > 0).mean()))
for name, c in (("k_iid_U26", cnt), ("k_const_4", cnt_k)):
    tot = sum(c.values())
    res[f"edd_choice_when_fifo_ne_spt_{name}"] = {k: round(v / tot, 4) for k, v in c.items()} | {"n": tot}
(OUT / "diagnostics.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
