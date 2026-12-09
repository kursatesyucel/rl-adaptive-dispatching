# Final Review — Revision v3

Statuses: **Resolved** · **Partially resolved** · **Not applicable** · **Deferred with scientific
justification** · **Unresolved**.

## P0

| Item | Status | Where |
|---|---|---|
| Oracle-Rollout is not an upper bound; exact oracle bounds only within the action space and on solved streams | Resolved | ORACLE_VALIDATION_REPORT §3; manuscript abstract, §v2, §v3, Discussion, Limitation (x), Conclusion |
| Exact DP verified (enumeration, DP, replay; inequalities vs Rollout/SPT/FIFO/EDD) | Resolved (no error in v2) | ORACLE_VALIDATION_REPORT; `tests/test_v3_oracles.py`; `analysis/v3/check_v2_inequalities.csv`, `exact_replay_check.csv` |
| Solved-stream coverage table | Resolved | ORACLE_COVERAGE_REPORT; Table `tab:cov` |
| Solved vs unsolved characteristics; S-hi definition | Resolved | ORACLE_COVERAGE_REPORT §2–3; Table `tab:shu` |
| Matched subsets A/B/C, same denominator | Resolved | MATCHED_SUBSET_ANALYSIS; Fig. `fig:v3matched` |
| SRPT verification and derivation | Resolved | MATHEMATICAL_VERIFICATION §4; manuscript §v2 |
| Objective terminology; metric relations; empty / zero-decision episodes | Resolved | MATHEMATICAL_VERIFICATION §1; manuscript §Metrics, `tab:obj` caption |
| Sign-flip resolution (p_min = 2/2^10; 40·p_min = 0.078125) | Resolved | STATISTICAL_VALIDATION_REPORT §1; manuscript §v3 |
| Equivalence margin rationale + post-hoc sensitivity (±0.10/0.25/0.50/1.00%) | Resolved | STATISTICAL_VALIDATION_REPORT §2; Table `tab:eqs` |
| CI rounding (0.00 lower bounds) | Resolved | STATISTICAL_VALIDATION_REPORT §3; `tab:v2h1` caption |
| Abstract and conclusion claims | Resolved | manuscript |
| "pre-registered" → "prospectively specified" | Resolved | manuscript (no remaining occurrence); AUDIT #15 |
| Reproducibility tied to a commit hash | Resolved | REPRODUCIBILITY_REPORT; `revision_v3/CHECKSUMS.sha256`; `scripts/v3/build_all.py` |

## P1

| Item | Status | Where |
|---|---|---|
| Privileged-information diagnostics (SPT-True, Rollout-True, Exact-True; information table) | Resolved | Table `tab:priv`; `analysis/v3/a6_privileged.csv` |
| Threshold selector | Resolved | ONLINE_BASELINES_REPORT; H7 |
| Contextual bandit | Resolved (primary at grid edge δ = 4, documented; extended grid via Amendment 1 before test) | ONLINE_BASELINES_REPORT |
| Oracle deviation analysis (decision dataset, counterfactuals, characteristics, common states, trajectory mismatch) | Resolved | ORACLE_DEVIATION_ANALYSIS; Fig. `fig:v3dev` |

## P2 (optional)

| Item | Status | Justification |
|---|---|---|
| Imitation learning (stream-level split, imbalance, PR-AUC, closed loop, always-SPT baseline) | Resolved | ONLINE_BASELINES_REPORT §1–2; Table `tab:il` |
| DAgger-style aggregation | Deferred with scientific justification | Closed-loop IL already collapses to SPT or loses; without features that predict deviations (precision < 10% on validation), aggregating more on-policy states is not expected to change the conclusion; noted as limitation |
| Online stochastic rollout (sampled future arrivals) | Deferred with scientific justification | Requires a forecasting model of arrivals, i.e. a new information assumption beyond the scope fixed in protocol v3; listed as limitation (xii) and as the open question of the paper |
| Larger seed counts | Deferred with scientific justification | H1 already replicated on three independent test sets with all intervals above zero; more seeds would only refine magnitudes of differences already below 0.6% |

## Manuscript requirements

| Item | Status |
|---|---|
| Professional English; abstract ~250 words | Resolved (253 words excl. markup) |
| Conditional Poisson wording | Resolved |
| Test-log limitation restored | Resolved |
| Rule-choice claims as hypotheses unless supported | Resolved (counterfactual analysis; explicit "does not establish a causal explanation") |
| E-numbering explanation | Resolved |
| Discussion distinguishes clairvoyant headroom / rollout lower bound / online gain | Resolved |
| Cautious conclusion | Resolved |
| Title re-evaluated | Resolved (new title) |
| Literature verified only; novelty narrowed; Wang & Usher abstract-only | Resolved (LITERATURE_VERIFICATION_REPORT) |
| No zero-gain bars for unsolved scenarios | Resolved (figures show no value for B-out/D-out exact) |
| Scope exclusions (Pareto, multi-server, RNN) | Not applicable (not added) |

## Remaining threats

* Synthetic workloads only; single server; mean waiting only.
* Exact headroom unknown on congested streams (lower bound only).
* The v3 online baselines are simple; a negative result for them does not rule out stronger online methods.
* Part A analyses are post-hoc.

No item is Unresolved.
