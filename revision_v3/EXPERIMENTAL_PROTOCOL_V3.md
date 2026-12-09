# Experimental Protocol v3 (revision v3)

Status: **frozen by the git commit that adds this file**, before any v3 training, tuning or v3 test-stream
generation. The protocol is stored in the project repository only; it was **not** registered on an external
registry. In the manuscript it is therefore called a *prospectively specified protocol*, not a
pre-registration. Protocols v1 (`protocol/FROZEN_v1.0.md`) and v2 (`revision_v2/EXPERIMENTAL_PROTOCOL_V2.md`)
are unchanged.

Principles: all v1 and v2 raw data, checkpoints and protocols are kept unchanged; new outputs go to
`results_v3/`, `analysis/v3/`, `figures/v3/`. Every analysis not listed here is labelled post-hoc. No
previously examined test stream (namespaces 3, 10, 11) is used to tune or select anything in v3.

## 1. Scope
v3 has two parts.
- **Part A, re-analysis of v2 data (no new training).** Corrections and additional reporting requested by
  the v3 review: oracle coverage, solved/unsolved comparison, matched-subset comparison, SRPT/oracle
  verification, equivalence-margin sensitivity, interval precision, privileged-information diagnostics.
  These analyses use the v2 test streams and are **post-hoc** (designed after v2 results were known);
  none selects a model or parameter.
- **Part B, new online baselines on an independent test set (prospective).** A threshold selector, a
  contextual bandit and imitation classifiers of Oracle-Rollout, tuned on training/validation namespaces
  only, then evaluated once on a new test namespace together with the existing v2 models and references.

## 2. Namespaces
| ns | use |
|---|---|
| 1 | training streams (v3 run seeds 2000–2004 for the bandit, 3000 for the imitation dataset) |
| 2 | validation (the v2 common validation set, 202 streams: 100 normal + 102 mixed) |
| 12 | **v3 test set (new)**: the ten main scenarios of v2 (same specifications and scenario ids 10–19), 200 streams each |
Namespace 12 is generated only after all Part-B methods are fixed (§7).

## 3. Clairvoyant references and bounds (definitions used throughout)
- Rule-switching action space R: at each decision epoch the distinct jobs chosen by FIFO, SPT and EDD on the
  scheduler's processing-time information.
- **Exact oracle** (`baselines_v2.exact_oracle`, DP over (t, queued set, next arrival), budget 10^5 states per
  stream): minimum total waiting over all sequences in R, with knowledge of future arrivals and true service
  times. On a solved stream it is a lower bound on the waiting of every policy whose decisions lie in R
  (fixed rules, learned selectors, Oracle-Rollout, any non-clairvoyant selector over the same rules), hence an
  **upper bound on the improvement over SPT attainable within R** on that stream. It is not the
  unrestricted scheduling optimum.
- **Oracle-Rollout**: one-step look-ahead with SPT continuation, clairvoyant. W_Rollout ≤ W_SPT on every
  stream (policy-improvement argument), W_Exact ≤ W_Rollout. It is an **achievable clairvoyant reference,
  not a bound**: there is no general order between Oracle-Rollout and the best non-clairvoyant policy.
- **SRPT bound**: W_LB = Σ (C_i^SRPT − a_i − p_i); preemptive relaxation, lower bound on the waiting of every
  non-preemptive schedule (any order, idle time allowed). It does not indicate attainable non-preemptive gains.
- Unsolved streams are never assigned a gain and never dropped silently; coverage is reported.

## 4. Part A analyses (post-hoc, v2 data)
A1 Verification: DP vs exhaustive enumeration vs replay of the returned sequence; inequalities W_LB ≤ W_Exact
   ≤ min(W_Rollout, W_SPT, W_FIFO, W_EDD) on all stored solved streams; independent SRPT re-implementation and
   hand-computed cases (`tests/test_v3_oracles.py`, `scripts/v3/check_v2_inequalities.py`,
   `scripts/v3/verify_exact_replay.py`).
A2 Coverage per scenario: total, solved, coverage %, SPT mean waiting on solved/unsolved streams, exact gain
   and rollout gain on solved streams; solved vs unsolved workload characteristics (jobs, decisions, mean and
   maximum queue length, realised load, processing-time CV, SPT waiting, burst parameters, DP states).
A3 Matched subsets: all methods on (a) all streams, (b) solved streams, (c) unsolved streams, relative to SPT
   on the same streams (two-level bootstrap for learned configurations, stream bootstrap otherwise; B=10 000).
A4 Equivalence-margin sensitivity for H3: margins ±0.10, ±0.25, ±0.50 (primary, unchanged), ±1.00 % of SPT;
   classification per cell: equivalent (90% interval inside margin), different (95% interval excludes 0),
   otherwise inconclusive; absolute differences in waiting units.
A5 Interval precision: all lower/upper bounds re-reported with 3 decimals where 2 decimals would show 0.00.
A6 Privileged-information diagnostics on the v2 noise sets (σ ∈ {0, 0.25, 0.5, 1} on A; σ=0.5 on L-hi,
   B-out, C-in): SPT-Est (existing), **SPT-True** (true p, no future), Oracle-Rollout-Est (existing: candidates
   on estimates, clairvoyant), **Oracle-Rollout-True** (candidates and continuation on true p), Exact-Est
   (existing), **Exact-True** (candidates on true p). True-action oracles have a different action space from
   the online selectors and are not bounds for them.
A7 Oracle deviation analysis (descriptive): decision-level dataset on Oracle-Rollout trajectories of the v2
   main test streams (first 50 streams per scenario), with online features, rollout action values of every
   distinct candidate, and exact action values on the S-hi instances. Association only, no causal claim.

## 5. Part B methods (all non-clairvoyant at decision time; same action space {FIFO, SPT, EDD})
B1 **Threshold selector (TS)**. Let S be the SPT job, and for c ∈ {FIFO job, EDD job} \ {S} let
   Δw_c = w_c − w_S and Δp_c = p̂_c − p̂_S (w = current waiting). c qualifies if Δw_c ≥ θ_w, Δp_c ≤ θ_p and
   queue length ≤ θ_q; if several qualify, the one with larger w is chosen (ties: FIFO); otherwise SPT.
   Grid θ_w ∈ {2, 5, 10, 20, 40}, θ_p ∈ {0.1, 0.25, 0.5, 1, 2}, θ_q ∈ {2, 4, 8, ∞} (100 configurations) plus
   pure SPT. Selection: lowest mean waiting on the common validation set; if no configuration is lower than
   SPT, TS = SPT and this is reported.
B2 **Contextual bandit (CB)**. Context: the 20 v2 features normalised with the common v2 normaliser, plus a
   bias. One ridge regression per action (λ = 1) predicting the cost-to-go of choosing that action's job and
   following SPT afterwards (additional total waiting from the decision epoch, computed by the training
   simulator); feedback is observed only for the executed job (every action selecting that same job receives
   the same observation, because it is the same decision). Exploration ε linear 1.0 → 0.05 over the first
   20% of 300 000 decisions, models refitted every 2 048 decisions. Deployment: deviate from SPT to the
   action with the lowest prediction only if its predicted saving exceeds δ, δ ∈ {0, 0.25, 0.5, 1, 2, 4}
   chosen per run on the common validation set. Training distributions Normal and Mixed (v2 specs), seeds
   2000–2004 each (10 runs). The training-time feedback uses simulated continuations (the same information
   class as Monte-Carlo returns in RL); the deployed policy uses only the online features. It is a
   surrogate one-step policy-improvement learner, not a solution of the full sequential problem.
B3 **Imitation of Oracle-Rollout (IL)** (P2, optional; run only after A1–A6 and B1–B2). Dataset: decision
   states of SPT trajectories on 1 000 Normal + 1 000 Mixed training streams (ns=1, seed 3000); label = the
   rule whose job Oracle-Rollout would choose (SPT preferred on ties; FIFO before EDD if they select the same
   job). Features as B2. Models: multinomial logistic regression, decision tree (depth 6), histogram gradient
   boosting, MLP (64×64); class-balanced weights where supported. Deployment: deviate to the most probable
   non-SPT class only if its probability ≥ τ, τ ∈ {0.5, 0.7, 0.9, 0.97, 0.99}, chosen on the common
   validation set (closed loop). Split is by stream (train ns=1, validation ns=2, test ns=12). Reported:
   precision, recall, F1, balanced accuracy, PR-AUC for "oracle deviates from SPT", confusion matrix,
   deviation rate, always-SPT baseline, and closed-loop waiting.
B4 Existing methods re-evaluated on ns=12 without any change: FIFO, SPT, EDD, HRRN (outside the action space;
   reported separately), Oracle-Rollout, exact oracle (budget 10^5), and the 40 v2 E1 models (DQN/PPO ×
   Normal/Mixed × seeds 1000–1009, best-validation checkpoints). The v2 Tabular selector and Aging-SPT were
   tuned to SPT in v2 and are reported as identical to SPT.
Not run (justification in FINAL_REVIEW.md): online stochastic rollout, larger-seed RL replication,
observation ablation.

## 6. Hypotheses and decision rules (Part B, prospective)
- **H6 (confirmatory replication of H1).** On ns=12 every DQN/PPO configuration is worse than SPT in every
  main scenario: 95% two-level interval of the excess above zero in all 40 cells.
- **H7 (confirmatory).** TS is equivalent to SPT within ±0.5% (90% stream-bootstrap interval) in all ten
  scenarios.
- **H8 (confirmatory).** On the solved streams of each scenario with ≥ 50 solved streams, no online method
  (TS, CB, IL, DQN, PPO) captures ≥ 25% of the exact clairvoyant gain: capture = (W̄_SPT − W̄_m)/(W̄_SPT −
  W̄_Exact) on the same streams; H8 holds if every point estimate is < 0.25 (intervals reported).
- **H9 (exploratory).** The best IL model has a validation PR-AUC above the deviation prevalence.
- All other quantities are descriptive. Pointwise intervals; no simultaneous-coverage claims.

## 7. Order of work
1. Commit this protocol (freeze).
2. Part A analyses (no training).
3. B1 tuning, B2 training and δ selection, B3 dataset/training and τ selection — training and validation
   namespaces only. Selected parameters written to `configs/v3/selected.json` and committed.
4. Generate ns=12 and evaluate every method once; raw files in `results_v3/raw`, never overwritten.
5. Analysis exactly as in §6 plus A3-style matched subsets on ns=12; anything else post-hoc.

## 8. Amendments
Any change after step 1 is recorded here with date, reason and whether any v3 test result was known.

### Amendment 1 (2026-12-09, before any v3 test stream (ns=12) was generated or evaluated)
**Observation (validation only).** For all ten CB runs the selected δ was 4, the upper edge of the
pre-specified grid, and the selected CB was 4–46% worse than SPT on the common validation set
(`results_v3/partb/cb_*.json`).
**Change.** The pre-specified CB (δ from the original grid, i.e. δ = 4) remains the **primary** CB result and is
evaluated on ns=12 unchanged. As a **secondary** analysis, δ ∈ {8, 16, 32, 64, 128, 256} was evaluated on the
validation set (`partb.py cb_ext`, `results_v3/partb/cb_ext_delta.json`). No δ was better than SPT; with growing
δ every run reverted to SPT (0.00% at δ = 256 for all runs). The secondary configuration "CB-ext" uses, per run,
the δ in the union of both grids with the lowest validation waiting (ties: larger δ) and is also evaluated
on ns=12. No hypothesis or decision rule in §6 is changed.
