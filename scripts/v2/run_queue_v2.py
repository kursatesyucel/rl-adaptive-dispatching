"""Revision v2 job queues (protocol v2, sections 4-6). Bounded parallelism (14), resumable
(train.py skips completed runs and re-runs incomplete ones under a new attempt id).

  python scripts/v2/run_queue_v2.py pilot     # 4 short runs, pipeline check (results_v2/pilot)
  python scripts/v2/run_queue_v2.py gtune     # E2 gamma re-tuning: 36 runs x 150k, seeds 100-101
  python scripts/v2/run_queue_v2.py main      # E1 + E2 + E5 main runs (needs configs/v2/gamma_selected.json)
  python scripts/v2/run_queue_v2.py eval      # test evaluation of all completed v2 main runs + baselines
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
RUNS = ROOT / "results_v2" / "runs"
NORM = "configs/v2/normalizer_common.json"
SEEDS = list(range(1000, 1010))          # 10 new training seeds (v1 used 0-4 and 100-101)
STEPS, EVAL_FREQ = 300_000, 10_000
GAMMAS = [0.99, 0.999, 1.0]
LR_GRID = {"dqn": [1e-4, 5e-4, 1e-3], "ppo": [1e-4, 3e-4, 1e-3]}


def v1_hp(algo):
    return json.load(open(ROOT / "configs" / "selected_hp.json"))[algo]["hp"]


def train_cmd(tag, algo, regime, seed, hp, steps=STEPS, val="common", out=RUNS, keep=True):
    c = [PY, str(ROOT / "scripts" / "train.py"), "--v2", "--algo", algo, "--regime", regime, "--seed", str(seed),
         "--steps", str(steps), "--eval-freq", str(EVAL_FREQ), "--tag", tag, "--hp", json.dumps(hp),
         "--normalizer", str(ROOT / NORM), "--val", val, "--out", str(out)]
    return c + (["--keep-ckpts"] if keep else [])


def g_tag(g):
    return "g" + str(g).replace(".", "")


def pilot_jobs():
    out = ROOT / "results_v2" / "pilot"
    return [(f"pilot_{al}_{rg}", train_cmd("pilot", al, rg, 4000, v1_hp(al), steps=30_000,
                                           val="noisy" if rg == "noisy" else "common", out=out))
            for al in ("dqn", "ppo") for rg in ("normal", "noisy")]


def gtune_jobs():
    jobs = []
    for al in ("dqn", "ppo"):
        for g in GAMMAS:
            for lr in LR_GRID[al]:
                hp = {**v1_hp(al), "gamma": g, "learning_rate": lr}
                for s in (100, 101):
                    tag = f"gtune-{g_tag(g)}-lr{lr:g}"
                    jobs.append((f"{tag}_{al}_s{s}", train_cmd(tag, al, "normal", s, hp, steps=150_000,
                                                                keep=False, out=ROOT / "results_v2" / "gtune")))
    return jobs


def main_jobs():
    sel = json.load(open(ROOT / "configs" / "v2" / "gamma_selected.json"))
    jobs = []
    for s in SEEDS:                       # seed-major order: partial completion still balanced
        for al in ("dqn", "ppo"):
            hp = v1_hp(al)
            jobs.append((f"e1_{al}_normal_s{s}", train_cmd("e1", al, "normal", s, hp)))
            jobs.append((f"e1_{al}_mixed_s{s}", train_cmd("e1", al, "mixed", s, hp)))
            jobs.append((f"e5_{al}_noisy_s{s}", train_cmd("e5", al, "noisy", s, hp, val="noisy")))
            for g in GAMMAS:
                hpg = {**hp, "gamma": g, "learning_rate": sel[al][str(g)]["learning_rate"]}
                jobs.append((f"e2{g_tag(g)}_{al}_s{s}", train_cmd(f"e2{g_tag(g)}", al, "normal", s, hpg)))
    return jobs


def eval_jobs():
    ev = [PY, str(ROOT / "scripts" / "v2" / "eval_v2.py")]
    raw = ROOT / "results_v2" / "raw"
    jobs = []
    for f in ("SPT", "FIFO", "EDD"):
        if not (raw / f"test_{f}.csv").exists():
            jobs.append((f"eval_{f}", ev + ["--fixed", f]))
    for k in (0, 1, 2):
        if not (raw / f"test_RandomRule_s{k}.csv").exists():
            jobs.append((f"eval_rr{k}", ev + ["--fixed", "RandomRule", "--random-seed", str(k)]))
    for b in ("HRRN", "Oracle-Rollout"):
        if not (raw / f"test_{b}.csv").exists():
            jobs.append((f"eval_{b}", ev + ["--baseline", b]))
    for rd in sorted(RUNS.iterdir()):
        rj = rd / "run.json"
        if not rj.exists() or json.loads(rj.read_text()).get("status") != "completed":
            continue
        for ck in ("best", "final"):
            if not (raw / f"test_{rd.name}_{ck}.csv").exists():
                jobs.append((f"eval_{rd.name}_{ck}", ev + ["--run", str(rd), "--ckpt", ck]))
    return jobs


def run(jobs, max_par=14):
    logs = ROOT / "logs" / "v2"
    logs.mkdir(parents=True, exist_ok=True)
    pending, running, failed = list(jobs), [], []
    print(time.strftime("%H:%M:%S"), "queue", len(jobs), "jobs", flush=True)
    while pending or running:
        while pending and len(running) < max_par:
            name, cmd = pending.pop(0)
            fh = open(logs / f"{name}.log", "a")
            running.append((name, subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT), fh))
            print(time.strftime("%H:%M:%S"), "start", name, flush=True)
        time.sleep(2)
        for r in list(running):
            if r[1].poll() is not None:
                r[2].close()
                running.remove(r)
                ok = r[1].returncode == 0
                if not ok:
                    failed.append(r[0])
                print(time.strftime("%H:%M:%S"), "ok" if ok else f"FAILED rc={r[1].returncode}", r[0],
                      f"({len(pending)} pending, {len(running)} running)", flush=True)
    print("QUEUE DONE; failed:", failed, flush=True)


if __name__ == "__main__":
    which = sys.argv[1]
    par = int(sys.argv[2]) if len(sys.argv) > 2 else 14
    if which == "headroom":
        sys.path.insert(0, str(ROOT / "src"))
        from dispatch import scenarios_v2 as SV
        names = list(SV.eval_sets(SV.load(), ("test", "noise_test", "small")))
        hr = ROOT / "results_v2" / "raw" / "headroom"
        jobs = [(f"headroom_{n}", [PY, str(ROOT / "scripts" / "v2" / "headroom_v2.py"), n])
                for n in names if not (hr / f"{n}.csv").exists()]
    else:
        jobs = {"pilot": pilot_jobs, "gtune": gtune_jobs, "main": main_jobs, "eval": eval_jobs}[which]()
    run(jobs, par)
