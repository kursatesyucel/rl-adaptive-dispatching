"""Common observation normaliser for all v2 runs (protocol v2, section 4.2).
Pools EXACTLY the data used for the two v1 normalisers (50 Normal + 50 Mixed training-distribution
streams, ns=5, RandomRule actions with generator seed 12345 per regime), so the only change w.r.t. v1 is
that both regimes now share one normaliser. Output: configs/v2/normalizer_common.json (frozen)."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from dispatch import scenarios as S  # noqa: E402
from dispatch.features import Normalizer  # noqa: E402
from fit_normalizer import collect  # noqa: E402

if __name__ == "__main__":
    out = ROOT / "configs" / "v2" / "normalizer_common.json"
    if out.exists():
        raise SystemExit(f"{out} exists (frozen)")
    cfg = S.load()
    X = np.concatenate([collect(*S.train_spec(cfg, r)) for r in ("normal", "mixed")])
    Normalizer.fit(X).save(out, meta=dict(regimes=["normal", "mixed"], n_streams_each=50, n_obs=len(X),
                                          ns=5, policy="RandomRule", note="pooled v1 normaliser data"))
    print("saved", out, X.shape)
