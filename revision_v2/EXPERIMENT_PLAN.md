# Experiment Plan and Status (revision v2)

Design, hypotheses and analysis: `EXPERIMENTAL_PROTOCOL_V2.md` (frozen, commit 4ffcf9a; Amendment 1 in
commit 1d713b2, before any v2 test evaluation). Runs and hashes: `EXPERIMENT_MANIFEST.json`.

| Step | What | Runs / items | Output | Status |
|---|---|---|---|---|
| P0 | Audit and corrections (no re-training) | — | `AUDIT_REPORT.md`, `CORRECTIONS_REPORT.md` | done |
| 1 | Protocol freeze | — | `EXPERIMENTAL_PROTOCOL_V2.md` | done |
| 2 | Common normaliser; baseline tuning on validation | — | `configs/v2/normalizer_common.json`, `baselines_tuned.json` | done (Tabular = all-SPT, Aging α = 0) |
| 3 | Pilot (pipeline check) | 4 × 30k steps; smoke evaluation on ns=4 | `results_v2/pilot`, `results_v2/smoke` | done |
| 4 | E2 learning-rate re-tuning for γ ∈ {0.99, 0.999, 1} | 36 × 150k | `results_v2/gtune`, `configs/v2/gamma_selected.json` | done |
| 5 | Amendment 1 (exact DP headroom, SRPT bound) | — | protocol | done |
| 6 | Main training E1 (40), E2 (60), E5 (20) | 120 × 300k | `results_v2/runs` | done (120/120 completed, 0 failed) |
| 7 | Test evaluation: baselines, oracle, best + final of every run | 6 + 1 + 240 | `results_v2/raw` | done (no failures) |
| 8 | Headroom (exact DP, SRPT bound) | 18 sets × 200 streams | `results_v2/raw/headroom` | done |
| 9 | Analysis as pre-specified | — | `analysis/v2`, `figures/v2`, `STATISTICAL_ANALYSIS_REPORT.md` | done (H1 supported; H2 not supported; H3 18/20 equivalent, 2 inconclusive; H5a supported) |
| 10 | Paper revision, verification | — | `paper/main.tex`, `main.pdf` | done (Section 7 added; abstract, discussion, limitations, conclusion revised; v1 text retained) |

Out of scope (agreed): multi-objective/Pareto, tail objectives, feature ablation, recurrent policies,
20 seeds.
