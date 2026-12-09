import numpy as np
from dispatch.stats import boot_mean, diff, holm, signflip_p


def test_boot_point_and_coverage():
    rng = np.random.default_rng(0)
    W = rng.normal(5, 1, size=(5, 100))
    pt, lo, hi, _ = boot_mean([W], B=2000)
    assert lo < pt < hi and abs(pt - W.mean()) < 1e-12


def test_paired_diff_zero_when_identical():
    V = np.random.default_rng(1).normal(3, 1, size=(1, 50))
    pt, lo, hi, _ = diff(V, V.copy(), B=500)
    assert pt == 0 and lo == 0 and hi == 0


def test_signflip_and_holm():
    rng = np.random.default_rng(2)
    a = rng.normal(1.0, 1, size=(5, 100)); b = np.zeros((1, 100))
    assert signflip_p(a, b, 2000) < 0.01
    h = holm({"x": 0.01, "y": 0.04, "z": 0.5})
    assert h["x"] == 0.03 and h["y"] == 0.08 and h["z"] == 0.5
