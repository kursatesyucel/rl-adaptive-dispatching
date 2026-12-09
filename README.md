# RL-based adaptive dispatching-rule selection under workload shift

Graduate ML course project. A DQN/PPO meta-policy chooses FIFO, SPT or EDD at each decision
epoch of a simulated single-server, non-preemptive queue. All data are **synthetic simulation
data**; nothing here was validated on a production system.

Status (2026-12-07): all phases done — simulator + 29 validation tests (37 after revision), pilots, HP search (48 runs),
protocol frozen (`protocol/FROZEN_v1.0.md`), 20 main runs, one-shot test evaluation, analysis, paper draft.

- Design: `protocol/PROTOCOL.md`, `protocol/EXPERIMENT_MATRIX.md`, `protocol/RISKS.md`
- Post-freeze changes: `protocol/CHANGELOG.md`
- Literature: `literature/literature_review.md`, `literature/references.bib`, `literature/verification_log.md`
- Paper: `paper/main.tex` → `paper/main.pdf`; Turkish explanation: `docs/ACIKLAMA_TR.md`

## Layout
```
src/dispatch/   workload.py sim.py features.py env.py metrics.py policies.py evaluate.py scenarios.py stats.py runlog.py
configs/        scenarios.yaml, hp_grid.yaml, selected_hp.json, normalizer_<regime>.json (frozen)
scripts/        pilot_workload.py fit_normalizer.py train.py run_queue.py select_hp.py eval_test.py analyze.py key_numbers.py tex_tables.py
tests/          simulator + statistics tests (pytest)
results/runs/   one directory per training run: run.json (metadata/status), val_curve.json, monitor.monitor.csv, best.zip, final.zip
results/raw/    test_<method>.csv/.json (per-stream metrics + metadata), decisions_<method>.npz (decision logs) — never overwritten
analysis/       tables (CSV/TeX) and key_numbers.json — every number in the paper
figures/        PDF/PNG figures
```
Run status values: `running`, `completed`, `failed`, `incomplete`. The failed first HP-search attempt
(import error before any run directory was created) left only logs in `logs/failed_attempt0/`; all
`results/runs/hp*` directories are the completed second attempt (see `protocol/CHANGELOG.md`).

## Setup (Windows, Python 3.12)
```bash
python -m venv env/venv
env/venv/Scripts/python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
env/venv/Scripts/python.exe -m pip install -r env/requirements.lock
```

## Live demo (about 10 seconds)
Runs the trained DQN/PPO selectors (best-validation checkpoints, training seed 0) against FIFO, SPT,
EDD and RandomRule on fresh job streams from a separate demo namespace, so they never overlap the
training, validation or test streams. Nothing in `results/` or `analysis/` is touched.
```bash
env/venv/Scripts/python.exe scripts/demo.py                         # scenario A, summary table
env/venv/Scripts/python.exe scripts/demo.py --scenario B-out --plot # heavy burst + queue-length plot
env/venv/Scripts/python.exe scripts/demo.py --trace 10              # step-by-step decisions of DQN
env/venv/Scripts/python.exe scripts/demo.py --list                  # available scenarios
```

## Presentation
`presentation/sunum.html` — a single self-contained file (slides, images and reveal.js embedded); download it and open it in a browser, works offline. Arrow keys to navigate, **S** for
speaker notes, **F** for full screen. Source: `presentation/sunum.md`; after editing it run
`python presentation/build.py`.

## Validate the simulator
```bash
env/venv/Scripts/python.exe -m pytest tests -q
```

## Quick trial (does not touch validation/test streams)
```bash
env/venv/Scripts/python.exe scripts/pilot_workload.py 40
env/venv/Scripts/python.exe scripts/train.py --algo ppo --regime normal --seed 0 --steps 20000 --eval-freq 5000 --val-n 20 --tag smoke
```

## Full pipeline (exact commands used)
```bash
P=env/venv/Scripts/python.exe
# normalisers (frozen; script refuses to overwrite)
$P scripts/fit_normalizer.py normal && $P scripts/fit_normalizer.py mixed
# hyperparameter search (48 runs, validation only) and selection
$P scripts/run_queue.py hpsearch 14
$P scripts/select_hp.py                      # -> configs/selected_hp.json
# main training (20 runs); re-running resumes: completed runs are skipped, interrupted ones re-run as _a<k>
$P scripts/run_queue.py main 14
# test evaluation (once, after freezing)
for f in FIFO SPT EDD RandomRule; do $P scripts/eval_test.py --fixed $f; done
for s in 1 2; do $P scripts/eval_test.py --fixed RandomRule --random-seed $s; done
for d in results/runs/main_*; do for c in best final; do $P scripts/eval_test.py --run $d --ckpt $c; done; done
# analysis, tables, figures
$P scripts/analyze.py && $P scripts/key_numbers.py && $P scripts/tex_tables.py
# paper
cd paper && tectonic main.tex
```
## Revision (post hoc, protocol/POSTHOC_v1.1.md) — exact commands used
```bash
P=env/venv/Scripts/python.exe
$P -m pytest tests -q                                   # 37 simulator + 3 statistics tests
$P scripts/audit_reproduce.py                           # independent recomputation of Tables 2-3 -> analysis/audit/
$P scripts/posthoc_diagnostics.py                       # W_pre share, EDD agreement (pilot namespace) -> analysis/posthoc/diagnostics.json
$P scripts/posthoc_common_val.py all 6                  # P1: saved checkpoints on common validation set -> results/posthoc/
$P scripts/run_queue.py ctrlg1 10                       # P2: gamma=1 control, Normal regime, 10 runs
bash scripts/eval_ctrlg1.sh                             # P2: test evaluation of the control (post hoc, selects nothing)
$P scripts/posthoc_analysis.py                          # -> analysis/posthoc/*.tex|csv|json
cd paper && tectonic main.tex
```
Revision documents: `docs/REVIZYON_DENETIM.md` (audit report), `docs/DEGISIKLIK_OZETI_TR.md` (change summary),
`literature/citation_audit_v2.md` (citation audit).

Pipeline smoke test without touching test streams: set `DISPATCH_SMOKE=1` (pilot namespace, 6 streams)
and redirect outputs with `DISPATCH_RAW`, `DISPATCH_AN`, `DISPATCH_FIG`, `DISPATCH_RUNPREFIX=pilot`.

## License and use
All rights reserved. No open-source license is granted: copying, modifying, redistributing or
reusing any part of this repository (code, data, trained models, figures, paper) requires prior
written permission from the author. To request permission, open an issue in this repository.
See `LICENSE`.

Note: local filesystem paths in `logs/failed_attempt0/` were replaced by `<project>` before publication.
