"""Load configs/scenarios.yaml and expose train / validation / test stream sets."""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

from .workload import make_stream, NS_TRAIN, NS_VAL, NS_TEST

ROOT = Path(__file__).resolve().parents[2]
CFG_PATH = ROOT / "configs" / "scenarios.yaml"


def load(path=CFG_PATH) -> dict:
    with open(path) as fh:
        return yaml.safe_load(fh)


def train_spec(cfg, regime):
    e = cfg["train"][regime]
    return e["spec"], e["scen_id"]


def _resolve(cfg, entry):
    if "ref" in entry:
        sec, key = entry["ref"].split(".")
        return cfg[sec][key]["spec"]
    return entry["spec"]


def validation_sets(cfg):
    """{name: (spec, scen_id, n)} — ns = NS_VAL."""
    return {k: (_resolve(cfg, v), v["scen_id"], v["n"]) for k, v in cfg["validation"].items()}


def test_sets(cfg, include_sweeps=True):
    """{name: dict(spec, scen_id, n, label, family, value)} — ns = NS_TEST."""
    out = {}
    for k, v in cfg["test"].items():
        out[k] = dict(spec=v["spec"], scen_id=v["scen_id"], n=v["n"], label=v["label"],
                      family="main", value=None)
    if include_sweeps:
        for fam, sw in cfg["sweeps"].items():
            for i, val in enumerate(sw["values"]):
                spec = copy.deepcopy(sw["template"])
                if fam == "burst_mult":
                    spec["burst"]["mult"] = val
                elif fam == "cv":
                    spec["processing"] = {"kind": "lognormal", "mean": 1.0, "cv": val}
                elif fam == "rho":
                    spec["arrival_rate"] = val  # E[p]=1 -> rho = lambda
                spec["name"] = f"{fam}={val}"
                out[spec["name"]] = dict(spec=spec, scen_id=sw["scen_base"] + i, n=sw["n"],
                                         label=None, family=fam, value=val)
    return out


def streams(spec, ns, scen_id, n):
    """Mixture specs are stratified: stream i uses component i % K (equal family weights)."""
    if "components" in spec:
        comps = spec["components"]
        out = []
        for i in range(n):
            js = make_stream(comps[i % len(comps)], ns, scen_id, i)
            js.meta["component"] = i % len(comps)
            out.append(js)
        return out
    return [make_stream(spec, ns, scen_id, i) for i in range(n)]


def validation_streams(cfg, name):
    spec, scen_id, n = validation_sets(cfg)[name]
    return streams(spec, NS_VAL, scen_id, n)
