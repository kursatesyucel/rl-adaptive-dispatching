# Reproducibility Report (revision v3)

## 1. Commits

| Commit | Content |
|---|---|
| fa47819 | Protocol v3 frozen (before any Part B tuning); oracle verification utilities and tests |
| dcd5aa8 | Part A analyses; Part B tuning/training on training + validation streams; Amendment 1; frozen selections `configs/v3/selected.json` — **before the v3 test set was generated** |
| **b88d76c** | One-time v3 test evaluation (namespace 12), all v3 results, analyses, tables, figures, reports and the revised manuscript. **All numbers in `paper/main.pdf` (revision v3) correspond to this commit.** |

v1 and v2 data are unchanged since their own revisions (see `revision_v2/EXPERIMENT_MANIFEST.json`).

## 2. Environment

Windows 11, Python 3.12.4 (`env/venv`), numpy 1.26.4, scipy 1.17.1, pandas 3.0.6, scikit-learn 1.9.1,
torch 2.15.0+cpu, stable-baselines3 2.4.1, gymnasium 1.0.0; Tectonic 0.17.0 for the PDF.

## 3. Checksums

`revision_v3/CHECKSUMS.sha256`: SHA-256 of every file in `results_v3/raw`, `results_v3/partb`, `configs/v3`,
`analysis/v3` and `figures/v3` (254 files) at commit b88d76c. Verify with
`sha256sum -c revision_v3/CHECKSUMS.sha256` from the project root.

## 4. Seeds and namespaces

SeedSequence namespaces (`src/dispatch/workload.py`): 1 train, 2 validation, 3 v1 test, 4 pilot,
5 normaliser, 7 demo, 8 benchmark, 9 action, 10 v2 test, 11 small instances (S-hi), **12 v3 test**. All
stream generation is deterministic given (namespace, scenario id, stream index). Training seeds of the v2
models: 1000–1009. IL models: `random_state=0`; bootstrap generators seeded in each script.

## 5. Pipeline

Expensive steps (run once; outputs committed):

| Step | Command | Output |
|---|---|---|
| A1 checks | `scripts/v3/check_v2_inequalities.py`, `scripts/v3/verify_exact_replay.py` | `analysis/v3/check_v2_inequalities.csv`, `exact_replay_check.csv` |
| A6 data | `scripts/v3/privileged_v3.py` | `results_v3/raw/privileged/` |
| A7 data | `scripts/v3/deviation_v3.py` | `results_v3/raw/deviation/` |
| Part B tuning/training | `scripts/v3/partb.py` with `ts`, `cb_all`, `cb_ext`, `il_data`, `il_train`, `select` | `results_v3/partb/`, `configs/v3/selected.json` |
| v3 test (once) | `scripts/v3/eval_v3.py all` | `results_v3/raw/test_*`, `headroom/`, `states/`; log `logs/v3_eval.log` |

Cheap steps (regenerate analyses, tables, figures, checksums and PDF from the raw results):

```
env/venv/Scripts/python.exe scripts/v3/build_all.py          # add --no-pdf to skip LaTeX
```

Tests: `env/venv/Scripts/python.exe -m pytest -q tests` → 99 passed (`logs/pytest_v3.log`).

## 6. Known non-determinism

None observed in simulation or analysis. Wall-clock fields (`sec`) in `exact_replay_check.csv` and timing
logs vary between runs and are not used in any result.
Checksums refer to the files as stored in the repository (LF line endings); a Windows checkout with
`core.autocrlf=true` converts text files to CRLF, so verify on a checkout with `core.autocrlf=false`.
