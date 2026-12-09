"""Loader for configs/v2/scenarios_v2.yaml (revision v2)."""
from __future__ import annotations

from pathlib import Path

import yaml

from .scenarios import streams
from .workload import NS_VAL, NS_TEST_V2, NS_SMALL_V2

CFG_V2 = Path(__file__).resolve().parents[2] / "configs" / "v2" / "scenarios_v2.yaml"


def load(path=CFG_V2) -> dict:
    with open(path) as fh:
        return yaml.safe_load(fh)


def train_spec(cfg, regime):
    e = cfg["train"][regime]
    return e["spec"], e["scen_id"]


def _spec(cfg, entry):
    if "ref" in entry:
        sec, key = entry["ref"].split(".")
        return cfg[sec][key]["spec"]
    return entry["spec"]


def validation_streams(cfg, name):
    e = cfg["validation"][name]
    if "union" in e:
        return [js for part in e["union"] for js in validation_streams(cfg, part)]
    return streams(_spec(cfg, e), NS_VAL, e["scen_id"], e["n"])


def eval_sets(cfg, families=("test", "noise_test", "small")):
    """{name: dict(spec, scen_id, n, ns, family)}"""
    out = {}
    for fam in families:
        ns = NS_SMALL_V2 if fam == "small" else NS_TEST_V2
        for k, v in cfg[fam].items():
            out[k] = dict(spec=v["spec"], scen_id=v["scen_id"], n=v["n"], ns=ns, family=fam)
    return out
