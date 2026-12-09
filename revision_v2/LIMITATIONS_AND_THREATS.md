# Limitations and Threats to Validity (revision v2)

Scope: the v1 study and the v2 replication/extension. Results: `STATISTICAL_ANALYSIS_REPORT.md`.

## Internal validity
- **Hyperparameter asymmetry (H4).** γ=0.9 uses the v1 hyperparameters, which were chosen on a larger
  grid. γ ∈ {0.99, 0.999, 1} re-tuned only the learning rate: 3 values, 2 seeds, 150k steps.
  Four of the six selected values lie on a grid edge.
- **Checkpoint selection.** Best-validation checkpoints use 202 validation streams, evaluated every
  10k steps. Final checkpoints differ strongly for γ ≥ 0.99 (up to +57.6%). The conclusions refer to
  the pre-specified best-validation rule.
- **Seed outliers.** PPO on B-out and D-out has one high-variance seed per regime. This makes the two
  corresponding H3 cells inconclusive. No run was excluded.
- **Code-version change during the queue.** 14 runs were started before `srpt_lower_bound` was added
  to `baselines_v2.py`. The training code does not use that file, and this was verified by recomputing
  the hash.
- **Post-hoc elements** are labelled as such: the rule-share analysis, and the Normal-vs-Noisy
  observation on the noise sets.

## Statistical conclusion validity
- **Sign-flip floor.** With 10 seeds the exact two-sided sign-flip test cannot go below p = 0.00195.
  With Holm correction over 40 tests, the H1 secondary test therefore cannot reach 0.05. The primary
  (interval) analysis is unaffected. Future protocols should use ≥ 12 seeds or a different family size.
- **Pointwise intervals.** Intervals are pointwise. Equivalence (H3) is intersection–union per cell;
  no simultaneous coverage is claimed.
- **Headroom on solved streams.** Exact-oracle gains are estimated on the streams solved within
  100 000 DP states (0–200 per scenario). Unsolved streams are about twice as congested under SPT. The
  solved-subset gain may therefore under- or over-state the all-stream gain, and B-out and D-out have no
  exact estimate.
- **Pilot-informed hypothesis.** H2 was formed after a nine-stream pilot (disclosed in the protocol) and
  restated in Amendment 1. Both changes were made before any test evaluation.

## Construct validity
- The oracles are **clairvoyant**: they know future arrivals and true processing times. Their gain is
  an upper reference for rule switching, not an attainable online target. Under noise most of the
  oracle's advantage reflects information the scheduler does not have.
- The SRPT bound covers all non-preemptive policies, not rule switching. It is loose (2–75%).
- The study optimises a single objective: mean waiting. Tail waiting, tardiness and fairness are only
  reported descriptively. v1 showed that SPT's tail is the worst under heavy overload.
- Noise model: multiplicative log-normal and mean-unbiased, with σ fixed per job. Biased or correlated
  estimates and learning of estimates were not studied.

## External validity
- **Synthetic data only.** There is one server and one queue, with no preemption, no setups and a finite
  arrival window. The workload generator is not calibrated to any real system.
- **Narrow method set.** Three rules, two algorithms (DQN, PPO; SB3 2.4.1), MLP 64-64 and a fixed
  20-feature observation. There were no recurrent policies, no feature ablation and no look-ahead
  features.
- **Fixed rule-dominance regime.** SPT dominates the fixed rules in every scenario. Settings where no
  rule dominates (multi-objective, weighted jobs, setups) were out of scope by agreement.

## Reproducibility threats
- Exact bit-for-bit reproduction of training needs the same hardware, thread count and library
  versions (`REPRODUCIBILITY_REPORT.md`). PyTorch CPU kernels may differ across machines.
- Intermediate checkpoints (`ckpt/`) are not in git because of their size; the best and final models
  are.
- The project license is "all rights reserved" (unchanged). This restricts reuse. Options are
  reported in `REPRODUCIBILITY_REPORT.md`, and no change was made without the author's approval.
