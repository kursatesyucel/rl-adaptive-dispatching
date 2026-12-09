"""Fit the frozen observation normaliser for a training regime.
Uses 50 streams of that regime's TRAINING distribution in the dedicated ns=5 namespace
(never validation/test), with RandomRule actions. Output: configs/normalizer_<regime>.json"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.sim import DispatchSim  # noqa: E402
from dispatch.workload import NS_NORM  # noqa: E402

N_STREAMS = 50


def collect(spec, scen_id, n=N_STREAMS):
    rng = np.random.default_rng(12345)
    X = []
    for js in S.streams(spec, NS_NORM, scen_id, n):
        sim = DispatchSim(js)
        pending = sim.reset()
        while pending:
            X.append(raw_features(sim))
            pending = sim.step(int(rng.integers(3)))
    return np.asarray(X)


if __name__ == "__main__":
    regime = sys.argv[1]
    cfg = S.load()
    spec, scen_id = S.train_spec(cfg, regime)
    X = collect(spec, scen_id)
    nz = Normalizer.fit(X)
    out = ROOT / "configs" / f"normalizer_{regime}.json"
    if out.exists():
        raise SystemExit(f"{out} exists (frozen). Delete deliberately and log in CHANGELOG to refit.")
    nz.save(out, meta={"regime": regime, "n_streams": N_STREAMS, "n_obs": len(X), "ns": NS_NORM,
                       "policy": "RandomRule"})
    print(regime, X.shape, "saved", out)
