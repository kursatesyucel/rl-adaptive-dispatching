# Online Baselines Report (revision v3, Part B)

Protocol: `revision_v3/EXPERIMENTAL_PROTOCOL_V3.md` (frozen in commit fa47819, before any Part B tuning;
Amendment 1 committed before the v3 test set was generated). Selections frozen in
`configs/v3/selected.json` (commit dcd5aa8). Test set: namespace 12 (`NS_TEST_V3`), 200 streams per main
scenario, generated after the selections were frozen and evaluated once (`scripts/v3/eval_v3.py all`,
log `logs/v3_eval.log`, all 90 jobs rc = 0).

## 1. Methods (all non-clairvoyant, same FIFO/SPT/EDD action space)

| Id | Method | Tuning (training/validation only) | Selected |
|---|---|---|---|
| TS | Threshold selector: SPT unless a FIFO/EDD candidate has (a_SPT − a_j) ≥ t_w, (p_j − p_SPT) ≤ t_p and queue ≤ t_q | grid t_w ∈ {2,5,10,20,40}, t_p ∈ {0.1,0.25,0.5,1,2}, t_q ∈ {2,4,8,∞}; validation mean waiting | t_w = 20, t_p = 0.25, t_q = 2 (validation −0.0024% vs SPT) |
| CB-Normal / CB-Mixed | Linear contextual bandit, per-action ridge regression (λ = 1) on decision context; target = SPT-continuation cost of the chosen job; deploy: deviate from SPT only if predicted saving > δ | δ ∈ {0, 0.25, 0.5, 1, 2, 4}; validation | δ = 4 (grid edge) for all training seeds |
| CB-ext-* | Amendment 1: extended δ grid, secondary | δ up to 256 | δ = 256 (≡ SPT in practice) |
| IL-LogReg / Tree / HGB / MLP | Classifiers predicting Oracle-Rollout deviations from SPT (labels from rollout on training streams; validation streams from a separate namespace = stream-level split); class-balanced weights (not available for the MLP); deviate if P(deviation) > τ | τ ∈ {0.5, 0.7, 0.9, 0.97, 0.99}; validation mean waiting | LogReg 0.99, Tree 0.99, HGB 0.97, MLP 0.99 |
| DQN/PPO (B4) | v2 E1 models, unchanged | — | best-validation checkpoints |

IL classification on validation (`results_v3/partb/il_classification_val.csv`): prevalence 0.036; PR-AUC
LogReg 0.114, Tree 0.098, HGB 0.127, MLP 0.136; Always-SPT baseline PR-AUC = prevalence. Precision at the
default threshold 7–9% (balanced weights); the MLP predicts no deviation at the default threshold.

## 2. Results on the v3 test set (`analysis/v3/tab_v3_online.tex`, `v3test_rel_spt.csv`)

| Method | vs SPT, all streams (range over 10 scenarios) | cells with 95% lo > 0 | max capture (solved) | job-level dev. rate | precision vs oracle |
|---|---|---|---|---|---|
| DQN-Normal | +0.03 … +0.18% | 10/10 | −0.032 | 1.69% | 2.9% |
| DQN-Mixed | +0.03 … +0.12% | 10/10 | −0.029 | 1.85% | 2.9% |
| PPO-Normal | +0.11 … +0.57% | 10/10 | −0.074 | 3.10% | 3.7% |
| PPO-Mixed | +0.11 … +0.49% | 10/10 | −0.096 | 3.92% | 3.8% |
| TS | −0.01 … +0.01% | 3/10 | 0.007 | 0.03% | 4.8% |
| CB-Normal | +7.5 … +91.2% | 10/10 | −5.8 | 48.0% | 3.1% |
| CB-Mixed | +8.0 … +123.2% | 10/10 | −7.3 | 52.4% | 3.1% |
| CB-ext-Normal | ±0.00% | 0/10 | 0.000 | 0.00% | – |
| CB-ext-Mixed | 0.00 … +0.15% | 0/10 | 0.000 | 0.01% | 1.8% |
| IL-LogReg | −0.02 … +16.7% (B-out 16.7, D-out 6.7) | 6/10 | 0.012 | 3.32% | 2.1% |
| IL-Tree | 0.00 … +0.01% | 0/10 | 0.000 | 0.00% | – |
| IL-HGB | 0.00 … +0.08% | 4/10 | −0.003 | 0.02% | 23% (13 deviations) |
| IL-MLP | 0.00% | 0/10 | 0.000 | 0.00% | – |
| Oracle-Rollout (clairvoyant) | −0.87 … −0.11% | 0/10 | 0.58 | 3.3% | 100% |

Exact gain on solved v3 streams (8 scenarios with ≥ 50 solved): 0.66–2.18%. Oracle-Rollout capture
0.38–0.58.

## 3. Hypotheses

* H6 supported (40/40 DQN/PPO cells above SPT, 0.025–0.565%).
* H7 supported (TS equivalent to SPT within ±0.5% in 10/10).
* H8 supported (max capture 0.012 < 0.25 over 104 method × scenario cells).
* H9 (exploratory) supported (PR-AUC 0.136 > 0.036).

## 4. Interpretation

No non-clairvoyant method captured a measurable share of the clairvoyant within-rule headroom. Methods
that deviate rarely (TS, CB-ext, IL-Tree/HGB/MLP) collapse to SPT; methods that deviate often (primary
CB, RL selectors, IL-LogReg) deviate at the wrong states (precision 2–4%, close to the 3.3% base rate of
oracle deviations) and lose. The imitation classifiers' low precision on held-out streams indicates that
the decision features available online carry little information about where the rollout's deviations
pay; this is consistent with the deviation value depending on future arrivals. These are simple
baselines; a stochastic rollout over sampled future arrivals was not tested (deferred; see FINAL_REVIEW).
