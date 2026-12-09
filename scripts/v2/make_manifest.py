"""Write revision_v2/EXPERIMENT_MANIFEST.json: every v2 run (status, config, seeds, timings, model
hashes incl. intermediate checkpoints), frozen configuration files and raw result files with SHA-256."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def main():
    runs = []
    for group in ("pilot", "gtune", "runs"):
        for rd in sorted((ROOT / "results_v2" / group).glob("*")):
            rj = rd / "run.json"
            if not rj.exists():
                continue
            r = json.loads(rj.read_text())
            runs.append(dict(
                group=group, run_id=r["run_id"], status=r["status"], tag=r["tag"], algo=r["algo"],
                regime=r["regime"], seed=r["seed"], gamma=r["hyperparameters"]["gamma"],
                learning_rate=r["hyperparameters"]["learning_rate"], normalizer=r["normalizer"],
                validation_set=r["validation_set"], train_steps=r["train_steps"],
                decision_steps=r.get("decision_steps"), best_step=r.get("best_step"),
                best_val_mean_wait=r.get("best_val_mean_wait"), wall_seconds=r.get("wall_seconds"),
                code_version=r.get("code_version"), counters_v2=r.get("counters_v2"),
                gradient_updates=r.get("gradient_updates"),
                models={f.name: sha(f) for f in (rd / "best.zip", rd / "final.zip") if f.exists()},
                checkpoints={f.name: sha(f) for f in sorted((rd / "ckpt").glob("*.zip"))}))
    frozen = {rel(p): sha(p) for p in sorted((ROOT / "configs" / "v2").glob("*")) if p.is_file()}
    frozen.update({rel(p): sha(p) for p in (ROOT / "configs" / "selected_hp.json",
                                             ROOT / "revision_v2" / "EXPERIMENTAL_PROTOCOL_V2.md")})
    raw = {rel(p): sha(p) for p in sorted((ROOT / "results_v2" / "raw").rglob("*")) if p.is_file()}
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    freeze = subprocess.run(["git", "log", "--format=%H %cI", "--diff-filter=A", "--",
                             "revision_v2/EXPERIMENTAL_PROTOCOL_V2.md"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    st = {}
    for r in runs:
        st.setdefault(r["group"], {}).setdefault(r["status"], 0)
        st[r["group"]][r["status"]] += 1
    out = dict(created=time.strftime("%Y-%m-%dT%H:%M:%S"), git_head=head, protocol_freeze_commit=freeze,
               run_status_counts=st, runs=runs, frozen_files=frozen, raw_results=raw)
    p = ROOT / "revision_v2" / "EXPERIMENT_MANIFEST.json"
    p.write_text(json.dumps(out, indent=1))
    print(p, st, len(raw), "raw files")


if __name__ == "__main__":
    main()
