"""Revision v3, Part B training and selection (protocol v3, sections 5 and 7). Training (ns=1) and common
validation (ns=2) streams only; nothing here touches a test namespace.

  python scripts/v3/partb.py ts                 # B1 grid search            -> results_v3/partb/ts_grid.csv
  python scripts/v3/partb.py cb <regime> <seed>  # B2 one bandit run + delta -> results_v3/partb/cb_<regime>_s<seed>.npz/json
  python scripts/v3/partb.py cb_all              # all 10 bandit runs in parallel
  python scripts/v3/partb.py il_data <split>     # B3 labelled states: split in {train_normal, train_mixed, val}
  python scripts/v3/partb.py il_train            # B3 classifiers + tau selection
  python scripts/v3/partb.py select              # write configs/v3/selected.json
"""
import itertools
import json
import pickle
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dispatch import scenarios_v2 as SV  # noqa: E402
from dispatch.env import StreamSampler  # noqa: E402
from dispatch.features import Normalizer, raw_features  # noqa: E402
from dispatch.metrics import episode_metrics  # noqa: E402
from dispatch.online_v3 import (INF, BanditSelector, ClassifierSelector, LinearBandit, ThresholdSelector,  # noqa: E402
                                context, oracle_label, spt_continuation_cost)
from dispatch.runlog import code_version, package_versions  # noqa: E402
from dispatch.sim import DispatchSim, SPT, run_policy  # noqa: E402
from dispatch.workload import NS_TRAIN, NS_VAL  # noqa: E402
from dispatch import scenarios as S1  # noqa: E402

OUT = ROOT / "results_v3" / "partb"
NORM = ROOT / "configs" / "v2" / "normalizer_common.json"
CFG = SV.load()
TW, TP, TQ = (2, 5, 10, 20, 40), (0.1, 0.25, 0.5, 1, 2), (2, 4, 8, INF)
DELTAS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
TAUS = (0.5, 0.7, 0.9, 0.97, 0.99)
CB_SEEDS = (2000, 2001, 2002, 2003, 2004)
CB_BUDGET = 300_000


def val_streams():
    return SV.validation_streams(CFG, "common")


def val_score(pol, streams=None):
    streams = streams if streams is not None else val_streams()
    return float(np.mean([episode_metrics(run_policy(js, pol))["mean_wait"] for js in streams]))


def _ts_score(cfg):
    tw, tp, tq = cfg
    return dict(tw=tw, tp=tp, tq=tq, val=val_score(ThresholdSelector(tw, tp, tq)))


def ts():
    grid = [(INF, 0.0, INF)] + list(itertools.product(TW, TP, TQ))
    with Pool(14) as pool:
        rows = pool.map(_ts_score, grid)
    d = pd.DataFrame(rows)
    d["rel_to_SPT"] = d.val / d.val.iloc[0] - 1
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "ts_grid.csv", index=False)
    print(d.sort_values("val").head(5).to_string())


def cb(regime, seed):
    seed = int(seed)
    out = OUT / f"cb_{regime}_s{seed}.json"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    norm = Normalizer.load(NORM)
    spec, scen_id = SV.train_spec(CFG, regime)
    sampler = StreamSampler(spec, NS_TRAIN, scen_id, run_seed=seed)
    rng = np.random.default_rng(np.random.SeedSequence([20261209, 3, seed, scen_id]))
    bandit = LinearBandit(21)
    t0, steps, episodes = time.time(), 0, 0
    while steps < CB_BUDGET:
        sim = DispatchSim(sampler())
        episodes += 1
        pending = sim.reset()
        while pending and steps < CB_BUDGET:
            x = context(sim, norm)
            eps = max(0.05, 1.0 - 0.95 * steps / (0.2 * CB_BUDGET))
            a = int(rng.integers(3)) if rng.random() < eps else int(np.argmin(bandit.predict(x)))
            cands = sim.candidates()
            j = cands[a]
            y = spt_continuation_cost(sim, j)
            bandit.update(x, y, [r for r in range(3) if cands[r] == j])
            pending = sim.step_job(j)
            steps += 1
            if steps % 2048 == 0:
                bandit.refit()
    bandit.refit()
    val = val_streams()
    scores = {str(dl): val_score(BanditSelector(bandit.beta, norm, dl), val) for dl in DELTAS}
    spt = val_score(lambda s: SPT, val)
    best = min(DELTAS, key=lambda dl: (scores[str(dl)], -dl))
    np.savez(OUT / f"cb_{regime}_s{seed}.npz", beta=bandit.beta)
    meta = dict(method="CB", regime=regime, seed=seed, steps=steps, episodes=episodes, budget=CB_BUDGET,
                lam=1.0, delta_grid=list(DELTAS), val_scores=scores, val_SPT=spt, delta=best,
                rel_to_SPT=scores[str(best)] / spt - 1, wall_s=time.time() - t0, code_version=code_version(),
                packages=package_versions())
    out.write_text(json.dumps(meta, indent=1))
    print("done", regime, seed, best, meta["rel_to_SPT"])


def cb_all():
    procs = [subprocess.Popen([sys.executable, __file__, "cb", r, str(s)])
             for r in ("normal", "mixed") for s in CB_SEEDS]
    print("rc", [p.wait() for p in procs])


def label_states(streams):
    """Decision states of SPT trajectories with >= 2 distinct candidates: online features + oracle label."""
    X, y, C, sid = [], [], [], []
    for i, js in enumerate(streams):
        sim = DispatchSim(js)
        pending = sim.reset()
        while pending:
            if len(set(sim.candidates())) > 1:
                lab, costs = oracle_label(sim)
                X.append(raw_features(sim))
                y.append(lab)
                C.append([costs[0], costs[1], costs[2]])
                sid.append(i)
            pending = sim.step(SPT)
    return np.asarray(X), np.asarray(y), np.asarray(C), np.asarray(sid)


def _label_chunk(args):
    spec, ns, scen_id, idxs = args
    from dispatch.workload import make_stream
    return label_states([make_stream(spec, ns, scen_id, k) for k in idxs])


def il_data(split):
    out = OUT / f"il_{split}.npz"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    if split.startswith("train_"):
        regime = split.split("_")[1]
        spec, scen_id = SV.train_spec(CFG, regime)
        if "components" in spec:   # stratified over mixture components, like the validation set
            jobs = [(spec["components"][k % 3], NS_TRAIN, scen_id, [3000 * 1_000_000 + k]) for k in range(1000)]
        else:
            jobs = [(spec, NS_TRAIN, scen_id, list(range(3000 * 1_000_000 + 50 * c, 3000 * 1_000_000 + 50 * c + 50)))
                    for c in range(20)]
    else:
        e = CFG["validation"]
        jobs = []
        for part in ("normal", "mixed"):
            ent = e[part]
            spec = SV._spec(CFG, ent)
            if "components" in spec:
                jobs += [(spec["components"][k % 3], NS_VAL, ent["scen_id"], [k]) for k in range(ent["n"])]
            else:
                jobs += [(spec, NS_VAL, ent["scen_id"], [k]) for k in range(ent["n"])]
    with Pool(14) as pool:
        parts = pool.map(_label_chunk, jobs)
    off, Xs, ys, Cs, ss = 0, [], [], [], []
    for X, y, C, s in parts:
        if len(X):
            Xs.append(X), ys.append(y), Cs.append(C), ss.append(s + off)
        off += 10_000
    np.savez_compressed(out, X=np.concatenate(Xs), y=np.concatenate(ys), C=np.concatenate(Cs),
                        stream=np.concatenate(ss))
    print("done", split, sum(len(y) for y in ys))


def il_models():
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.neural_network import MLPClassifier
    return {"LogReg": LogisticRegression(max_iter=2000, class_weight="balanced"),
            "Tree": DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=0),
            "HGB": HistGradientBoostingClassifier(class_weight="balanced", random_state=0),
            "MLP": MLPClassifier(hidden_layer_sizes=(64, 64), max_iter=200, early_stopping=True, random_state=0)}


def _tau_score(args):
    name, tau = args
    norm = Normalizer.load(NORM)
    model = pickle.loads((OUT / f"il_{name}.pkl").read_bytes())
    return name, tau, val_score(ClassifierSelector(model, norm, tau))


def il_train():
    from sklearn.metrics import average_precision_score, balanced_accuracy_score, confusion_matrix, f1_score, \
        precision_score, recall_score
    norm = Normalizer.load(NORM)
    tr = [np.load(OUT / f"il_train_{r}.npz") for r in ("normal", "mixed")]
    Xtr = norm(np.concatenate([d["X"] for d in tr]))
    ytr = np.concatenate([d["y"] for d in tr])
    va = np.load(OUT / "il_val.npz")
    Xva, yva = norm(va["X"]), va["y"]
    rows = []
    prev = float((yva != SPT).mean())
    rows.append(dict(model="Always-SPT", precision=0.0, recall=0.0, f1=0.0, balanced_acc=0.5, pr_auc=prev,
                     prevalence=prev, train_n=len(ytr), train_dev_rate=float((ytr != SPT).mean())))
    for name, m in il_models().items():
        m.fit(Xtr, ytr)
        (OUT / f"il_{name}.pkl").write_bytes(pickle.dumps(m))
        pr = m.predict_proba(Xva)
        k_spt = list(m.classes_).index(SPT)
        score_dev = 1 - pr[:, k_spt]
        pred = m.predict(Xva)
        yd, pdv = (yva != SPT), (pred != SPT)
        rows.append(dict(model=name, precision=precision_score(yd, pdv, zero_division=0),
                         recall=recall_score(yd, pdv), f1=f1_score(yd, pdv),
                         balanced_acc=balanced_accuracy_score(yd, pdv), pr_auc=average_precision_score(yd, score_dev),
                         prevalence=prev, train_n=len(ytr), train_dev_rate=float((ytr != SPT).mean()),
                         confusion=json.dumps(confusion_matrix(yva, pred, labels=[0, 1, 2]).tolist())))
    pd.DataFrame(rows).to_csv(OUT / "il_classification_val.csv", index=False)
    with Pool(14) as pool:
        res = pool.map(_tau_score, [(n, t) for n in il_models() for t in TAUS])
    pd.DataFrame(res, columns=["model", "tau", "val"]).to_csv(OUT / "il_tau_val.csv", index=False)
    print(pd.DataFrame(rows).to_string())


def select():
    out = ROOT / "configs" / "v3" / "selected.json"
    if out.exists():
        raise SystemExit(f"exists (frozen): {out}")
    g = pd.read_csv(OUT / "ts_grid.csv")
    spt = float(g.val.iloc[0])
    b = g.iloc[int(np.argmin(g.val.values))]
    ts_sel = dict(tw=b.tw, tp=b.tp, tq=b.tq, val=float(b.val), rel_to_SPT=float(b.val / spt - 1),
                  equals_SPT=bool(b.val >= spt - 1e-12))
    cb = {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob("cb_*_s*.json"))}
    cb_sel = {k: dict(delta=v["delta"], rel_to_SPT=v["rel_to_SPT"]) for k, v in cb.items()}
    ext = json.loads((OUT / "cb_ext_delta.json").read_text())      # Amendment 1 (secondary)
    cbx_sel = {}
    for k, v in cb.items():
        allv = {float(d): s for d, s in {**v["val_scores"], **ext[k]}.items()}
        d = min(allv, key=lambda x: (allv[x], -x))
        cbx_sel[k] = dict(delta=d, rel_to_SPT=allv[d] / v["val_SPT"] - 1)
    il_sel = {}
    if (OUT / "il_tau_val.csv").exists():
        t = pd.read_csv(OUT / "il_tau_val.csv")
        for m, gg in t.groupby("model"):
            r = gg.sort_values(["val", "tau"], ascending=[True, False]).iloc[0]
            il_sel[m] = dict(tau=float(r.tau), val=float(r.val), rel_to_SPT=float(r.val / spt - 1))
    res = dict(validation="common ns=2 n=202", SPT_val=spt, TS=ts_sel, CB=cb_sel, CB_ext=cbx_sel, IL=il_sel,
               written=time.strftime("%Y-%m-%dT%H:%M:%S"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))



DELTAS_EXT = (8.0, 16.0, 32.0, 64.0, 128.0, 256.0)


def _cb_ext_one(key):
    norm = Normalizer.load(NORM)
    beta = np.load(OUT / f"{key}.npz")["beta"]
    val = val_streams()
    return key, {str(dl): val_score(BanditSelector(beta, norm, dl), val) for dl in DELTAS_EXT}


def cb_ext():
    """Protocol v3 Amendment 1 (validation only, before any v3 test stream): extended delta grid for CB."""
    out = OUT / "cb_ext_delta.json"
    if out.exists():
        raise SystemExit(f"exists: {out}")
    keys = sorted(p.stem for p in OUT.glob("cb_*.npz"))
    with Pool(10) as pool:
        res = dict(pool.map(_cb_ext_one, keys))
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    globals()[cmd](*args)
