# Oracle Deviation Analysis (revision v3, Part A7)

Status: **post-hoc, descriptive**, v2 test sets (main scenarios). Scripts: `scripts/v3/deviation_v3.py`
(data, `results_v3/raw/deviation/`), `scripts/v3/deviation_analysis.py` (→ `analysis/v3/a7_*.csv`,
`a7_numbers.json`, `figures/v3/fig_v3_deviation.{pdf,png}`). v3 test-set common-state results:
`analysis/v3/v3test_common_states.csv`.

## 1. Decision dataset

Every decision state on Oracle-Rollout's own trajectory at which at least two rules select different jobs
(81,998 states). For each: queue length, variance of the waiting jobs' processing times, gap between the
two shortest jobs (dp12), maximum waiting time in the queue, recent arrival rate, burst indicator, the
oracle's choice, and the rollout value of each distinct rule choice (SPT continuation).

## 2. Findings

* Deviation rate from SPT: 1.53% (1,251 deviations, 2.5 per stream), mostly towards FIFO.
* By queue length: 3.5% at 2 jobs, 2.3% at 3–4, 1.0% at 5–8, 0.7% at 9–16, 0.4% at ≥ 17.
* Concentration: the top 10% of deviations by one-step advantage give 76.7% of the total improvement.
  Telescoping identity W_SPT − W_Rollout = Σ one-step advantages along the oracle trajectory verified to
  4.5e-13.
* Characteristics of deviation states vs states where SPT was kept (medians,
  `a7_oracle_deviation_characteristics.csv`): queue length 3 vs 6, processing-time variance 0.89 vs 1.77,
  dp12 0.55 vs 0.33, maximum waiting 10.5 vs 19.7; recent arrival rate and burst indicator did not differ
  at the median.
* Counterfactuals (rollout with SPT continuation): the extra waiting of a non-SPT choice grows with the
  queue (median 1.34 FIFO / 0.69 EDD at 2 jobs; 41 / 13 at ≥ 17). A non-SPT choice is beneficial in only
  5–7% of cases even at 2 jobs.
* Exact vs rollout (S-hi, all solved): agreement 99.0%; deviation rates 2.0% (exact) and 2.5% (rollout);
  P(exact deviates | rollout deviates) = 0.70, P(rollout deviates | exact deviates) = 0.87; correlation of
  one-step advantages 0.66.

## 3. Common-state comparison (job level)

On the states of SPT's trajectories (81,230 decision states, v2 tests), every policy's chosen *job* is
compared with SPT's and the oracle's:

| Policy | job-level deviation rate | precision vs oracle deviation | recall | mean one-step advantage of own deviations |
|---|---|---|---|---|
| Oracle-Rollout | 3.17% | 1 | 1 | > 0 |
| DQN (2 regimes) | 1.7–1.9% | 2.6–3.2% (with PPO) | 1.4–4% | −0.47 … −1.31 (all learned) |
| PPO (2 regimes) | 3.1–3.9% | | | |

v3 test set (`v3test_common_states.csv`): oracle 3.3%; DQN 1.7–1.9%, PPO 3.1–3.9%, precision 2.9–3.8%;
TS 0.03%; CB primary 48–52% (precision 3.1%); CB-ext ≈ 0; IL-LogReg 3.3% (precision 2.1%); IL-Tree / MLP ≈ 0.

## 4. Correction of a v2 reporting error

v2 compared Oracle-Rollout's job-level deviation rate (1.5%) with the learned selectors' **rule-level**
non-SPT shares (6–15%) and wrote that they deviated "four to ten times as often". Rule-level shares count
choices of FIFO/EDD that select the same job as SPT, so the comparison was invalid. On the job level the
learned selectors deviate at a similar rate to the oracle (1.7–3.9% vs 3.2%) but at different states and
with negative average effect. The manuscript paragraph was replaced (status: corrected; the v2 CSV is
retained unchanged).

## 5. Trajectory mismatch

Classifiers trained on oracle-trajectory states (Part B3) are deployed on their own trajectories; on B-out
and D-out (long queues) the logistic-regression classifier's false positives were costly (16.7% and 6.7%
worse than SPT on the v3 test set), consistent with the covariate-shift problem of imitation learning
(Ross et al., 2011). DAgger-style data aggregation was not run (out of scope; Deferred).
