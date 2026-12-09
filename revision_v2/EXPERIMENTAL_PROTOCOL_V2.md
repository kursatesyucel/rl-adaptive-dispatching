# Experimental Protocol v2 (pre-registered)

Status: **FROZEN** when committed to git (the commit hash of this file is the freeze reference).
Changes after freezing are recorded as numbered amendments at the end of this file, with date and
reason. No amendment may depend on v2 test results.

Scope (agreed 2026-12-09): audit priorities P0 (done, `CORRECTIONS_REPORT.md`) and P1, plus one P2 item
(processing-time uncertainty). **Not** in scope: multi-objective/Pareto training, tail-waiting objectives,
feature ablation, recurrent policies, 20 seeds.

v1 results (`results/`) are preserved unchanged. All v2 outputs live in `results_v2/`, `analysis/v2/`,
`figures/v2/`, `configs/v2/`.

## 1. Questions and hypotheses

Primary metric throughout: episode-averaged mean waiting time, relative to SPT on the same streams
(`excess = 100·(mean_wait(method)/mean_wait(SPT) − 1)`, computed on stream-set means).

| ID | Question | Pre-registered hypothesis / prediction | Type |
|---|---|---|---|
| H1 | Replication of v1 RQ1 with 10 seeds, a common normaliser and common validation | Every learned γ=0.9 configuration (DQN/PPO × Normal/Mixed) has excess ≥ 0 on every main test scenario; no 95% interval lies entirely below 0. | confirmatory |
| H2 | How much can **any** switching among FIFO/SPT/EDD gain over SPT? | The privileged rollout oracle (§5) improves on SPT by less than 1% in every main scenario. *Disclosure: formed after a pilot of the oracle on 9 pilot-namespace streams (gains 0.03–0.78%).* | confirmatory (pilot-informed) |
| H3 | Controlled Normal vs Mixed (only the training distribution differs) | For each algorithm and main scenario the Mixed−Normal difference lies within the equivalence margin ±0.5% (TOST, §8). | confirmatory |
| H4 | Discount factor | Exploratory, two-sided: does γ ∈ {0.99, 0.999, 1} (each re-tuned) change the excess relative to γ=0.9? No directional prediction. | exploratory |
| H5 | Processing-time uncertainty | (a) SPT's advantage over FIFO and EDD shrinks as estimation noise σ grows. (b) A selector trained under σ=0.5 does not beat SPT-on-estimates by more than the oracle headroom. | (a) confirmatory, (b) exploratory |

Equivalence margin (H3): 0.5% of SPT mean waiting. Justification: smaller than every v1 difference that
was discussed as practically relevant (v1 B-out PPO +0.87%), and about ten times the median 95% half-width
expected with 10 seeds (power check §9).

## 2. Unchanged from v1
Simulator, reward (r = −∫Q dt / 5), observation features, action space {FIFO, SPT, EDD}, network sizes,
training budget (300 000 decision steps; PPO rounds to 301 056), evaluation every 10 000 steps, best
checkpoint by validation mean waiting, v1 hyperparameters for γ=0.9 (`configs/selected_hp.json`).
Regression test: with exact information the v2 code reproduces stored v1 test results bit for bit
(`tests/test_v2_uncertainty.py`).

## 3. Changes relative to v1 (and why)
1. **Common observation normaliser** for all v2 runs (`configs/v2/normalizer_common.json`): fitted on the
   pooled data of the two v1 normalisers. Removes the normalisation confounder of v1 RQ3 (audit A4).
2. **Common validation set** for E1 and E2: union of the v1 Normal (100) and Mixed (102) validation streams
   (ns=2). Removes the model-selection confounder of v1 RQ3. E5 selects on its own noisy validation set.
3. **10 new training seeds** 1000–1009 (v1 used 0–4; HP search 100–101); training streams are disjoint from v1.
4. **All checkpoints kept** (`ckpt/step_*.zip` every 10 000 steps; not in git, see REPRODUCIBILITY_REPORT).
5. **New test namespace** ns=10, 200 streams per scenario (v1: ns=3, 100). The v1 test set has been seen;
   the v2 test set has not been generated or inspected before this freeze.
6. **Processing-time estimates** (E5): the scheduler (rules, features) sees p̂ = p·exp(ε − σ²/2),
   ε ~ N(0, σ²), E[p̂|p] = p; service uses the true p. Due dates are set from p̂ (d = a + k·p̂) so they cannot
   leak the true processing time (audit C1). With σ=0 streams equal the exact-information streams.

## 4. Experiments and runs

| Exp | Runs | Regime / setting | Validation | Seeds | Count |
|---|---|---|---|---|---|
| E1 | DQN, PPO | Normal, Mixed; γ=0.9, v1 HP | common | 1000–1009 | 40 |
| E2-tune | DQN, PPO | Normal; γ ∈ {0.99, 0.999, 1}; learning rate ∈ {1e-4, 5e-4 or 3e-4, 1e-3}; 150k steps | common | 100, 101 | 36 |
| E2 | DQN, PPO | Normal; γ ∈ {0.99, 0.999, 1} with selected learning rate (γ=0.9 = E1 Normal) | common | 1000–1009 | 60 |
| E5 | DQN, PPO | Noisy (Normal workload, σ=0.5); γ=0.9, v1 HP | noisy (ns=2, id 2, 100 streams) | 1000–1009 | 20 |

E2 learning-rate selection: per (algorithm, γ), the grid value with the lowest mean of the two seeds'
best validation scores; ties → v1 value. Written to `configs/v2/gamma_selected.json` before E2 main runs.
γ=0.9 keeps the v1 hyperparameters (tuned in v1 on a larger grid); this asymmetry is reported.

Failure handling: a failed or interrupted run is re-run from scratch under a new attempt id; all attempts
stay on disk. No completed run is excluded for any reason related to its results.

## 5. Baselines (no training)
- Fixed rules FIFO, SPT, EDD; RandomRule (3 seeds).
- **Tabular selector** (same action space): one rule per queue-length bin {2, 3–4, 5–8, 9–16, 17+},
  coordinate descent on the common validation set (`scripts/v2/tune_baselines.py`).
- **Aging-SPT** (job-level, outside the action space): priority p̂ − α·wait, α tuned on the grid
  {0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1} on the common validation set.
- **HRRN** (job-level): highest (wait + p̂)/p̂.
- **Oracle-Rollout** (privileged, not deployable): at each decision tries every distinct rule candidate,
  completes the episode with SPT using full knowledge of future arrivals and true processing times, keeps
  the best. A one-step rollout of SPT, hence never worse than SPT on any stream. Upper reference for the
  value of rule switching.
- **Exact oracle** on small instances (ns=11, 200 streams, T_arr=40, ρ=0.95): exhaustive search over all
  distinct rule sequences, to measure how far Oracle-Rollout is from the true optimum of rule switching.
- Not included, with reasons: WSPT (identical to SPT without job weights); SPT imitation (the action space
  contains SPT, so perfect imitation equals SPT); non-privileged rollout over known jobs only (without
  future arrivals SPT minimises total waiting of a fixed job set, so it always returns SPT); contextual
  bandit (the tabular selector is its tuned, state-binned special case).

Tuning outcome recorded at freeze (validation only): Tabular table = all-SPT; Aging-SPT α = 0. Both are
therefore identical to SPT and are reported as such; they are not evaluated separately on the test set.

## 6. Test sets (ns=10, 200 streams each)
- Main: the ten v1 scenarios A, L-lo, L-hi, B-in, B-out, C-in, C-tail, C-bimodal, D-in, D-out.
- Noise (E5): A with σ ∈ {0, 0.25, 0.5, 1}; L-hi, B-out, C-in with σ=0.5.
- Every method is evaluated on all main and noise sets (`configs/v2/scenarios_v2.yaml`).
Learned models: best-validation checkpoint (primary) and final checkpoint (secondary).

## 7. Order of work
1. Freeze this protocol (commit).
2. Pilot: 4 runs × 30k steps (DQN/PPO × Normal/Noisy, seed 4000, `results_v2/pilot`) and smoke evaluation
   on the pilot namespace — pipeline check only, nothing is selected from it.
3. E2-tune → `gamma_selected.json` (commit).
4. E1, E2, E5 main runs.
5. Test evaluation of all methods, once. Raw files are never overwritten.
6. Analysis exactly as in §8; anything else is labelled post-hoc.

## 8. Statistical analysis (fixed in advance)
- Unit of inference: training seed (10) × test stream (200); paired two-level bootstrap (seeds and streams
  resampled, the same stream weights for all methods in a comparison), B = 10 000, percentile intervals
  (`src/dispatch/stats.py`, unchanged from v1).
- H1: 95% interval of excess over SPT for 4 configurations × 10 scenarios; Holm-adjusted seed-level
  sign-flip permutation p-values (two-sided) as secondary.
- H2: per-scenario Oracle-Rollout gain over SPT, stream bootstrap 95% interval; hypothesis holds if every
  upper bound < 1%.
- H3: TOST at ±0.5%: equivalence on a scenario is declared if the **90%** two-level bootstrap interval of
  Mixed−Normal (in % of SPT mean waiting) lies inside (−0.5, 0.5). Reported for all 2 × 10 cells; no
  multiplicity adjustment for equivalence (intersection–union).
- H4: per algorithm and γ ≠ 0.9: difference to γ=0.9 averaged over the ten main scenarios (equal weights),
  95% interval; Holm over the 6 comparisons for the sign-flip p-values. Per-scenario values descriptive.
- H5(a): excess of FIFO and EDD over SPT on A at σ ∈ {0, 0.25, 0.5, 1} (stream bootstrap); holds if the
  excess decreases monotonically in σ for both rules. H5(b): Noisy-trained vs SPT on the noise sets,
  descriptive with 95% intervals; compared with Oracle-Rollout gain on the same sets.
- Secondary metrics (p95 waiting, tardiness) descriptive only.
- Effect sizes are reported as % of SPT mean waiting with intervals; no claims from p-values alone.

## 9. Power check (from v1, before any v2 run)
Seed-to-seed SD of the excess over SPT in v1 (per configuration and scenario): median 0.06 pp, max
1.6 pp (PPO-Mixed, B-out). Expected 95% half-width of the seed component: 0.043 pp (median) / 1.0 pp
(max) with 10 seeds, vs 0.06 / 1.4 with 5. The margin ±0.5% is therefore testable for most cells; cells
like B-out may remain inconclusive, which will be reported as such.

## 10. Compute estimate
≈ 156 training runs (36 at half budget) ≈ 8 min each single-threaded, 14 in parallel: about 1.5–2 h;
evaluation ≈ 1 h. Hardware and software as in v1 (`revision_v2/REPRODUCIBILITY_REPORT.md`).

## Amendments

### Amendment 1 (2026-12-09, before any v2 test stream was generated or evaluated)
**Reason.** Pilot work on pilot-namespace streams (ns=4) showed (i) that exhaustive search can be replaced
by an exact dynamic programme (the state at a decision epoch is (t, queued set, next arrival); verified
equal to brute force in `tests/test_v2_baselines.py`), which solves many full-size streams, and (ii) that
the one-step rollout can understate the attainable gain (one L-hi pilot stream: rollout 0.17%, exact
0.64%). The rollout gain is therefore only a **lower** bound on the headroom of rule switching, and H2
as frozen could not be decided from it.
**Changes.**
1. Headroom is reported with three quantities per stream (`scripts/v2/headroom_v2.py`):
   rollout gain (lower bound); exact gain from the DP with a budget of 100 000 states per stream
   (unsolved streams are counted and reported, never dropped silently); and the gain bound
   1 − W_LB/W_SPT with W_LB from preemptive SRPT, a lower bound on the total waiting of *any*
   non-preemptive policy (upper bound on any headroom, not only rule switching).
2. H2 is restated: *rule switching cannot improve on SPT by 1% or more.* Supported in a scenario if the
   rollout gain and the exact gain on solved streams are < 1% (upper 95% bound); the SRPT bound is
   reported as context. Where many streams are unsolved, the conclusion for that scenario is
   "inconclusive".
3. E4 small instances: included in the same script (set S-hi, ns=11); `exact_oracle_check.py` dropped.
No other part of the protocol changes.
