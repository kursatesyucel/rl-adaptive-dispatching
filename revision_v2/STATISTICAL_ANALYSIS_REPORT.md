# Statistical Analysis Report (revision v2)

All analyses follow `EXPERIMENTAL_PROTOCOL_V2.md` §8 (frozen in 4ffcf9a; Amendment 1 in 1d713b2, before any
v2 test stream was generated). Anything not specified there is marked **POST-HOC**.
Numbers are read from `analysis/v2/*.csv` and `v2_numbers.json`, produced by `scripts/v2/analyze_v2.py`
from `results_v2/raw/`. The v1 results (`results/`, `analysis/*.csv`) are unchanged.

Run inventory: 120/120 main runs completed (E1 40, E2 60, E5 20), 36/36 E2-tune runs, 4 pilot runs; no
failures, no re-runs, no exclusions (`EXPERIMENT_MANIFEST.json`). Test evaluation: 6 fixed/random
baselines, HRRN, Oracle-Rollout, and best and final checkpoints of all 120 runs (240) on 17 test sets × 200
streams (ns=10); exact DP and SRPT bound on 18 sets (incl. S-hi, ns=11).

Convention: excess = 100·(mean waiting(method)/mean waiting(SPT) − 1) in %, positive = worse than SPT;
intervals are 95% two-level (seed × stream) paired bootstrap percentile intervals, B = 10 000, unless
stated otherwise. 10 training seeds (1000–1009) × 200 test streams.

## H1 — replication of v1 RQ1 (confirmatory). **Supported.**
Prediction: every γ=0.9 configuration (DQN/PPO × Normal/Mixed) has excess ≥ 0 on every main scenario; no
95% interval entirely below 0.

- Best-validation checkpoints, 40 cells (`v2_h1_rel_spt.csv`, `v2_table_h1.tex`): excess 0.02–0.53%; all
  40 point estimates > 0; **all 40 intervals lie entirely above 0** (smallest lower bound 0.005, DQN-Normal
  on B-out). No interval below 0.
  - DQN: 0.02–0.22% (Normal), 0.03–0.17% (Mixed). PPO: 0.09–0.53% (Normal), 0.12–0.44% (Mixed).
  - Largest: PPO-Normal on D-out 0.53 [0.14, 1.04] and B-out 0.50 [0.12, 1.04].
- Final checkpoints (secondary): 0.10–0.77% (DQN-Normal), 0.30–0.88% (DQN-Mixed), 0.16–0.48%
  (PPO-Normal), 0.20–0.67% (PPO-Mixed).
- Secondary test (seed-level exact sign-flip, two-sided, Holm over 40): raw p = 0.0020 in 38 cells and
  0.0039 in 2; Holm-adjusted p = 0.078 in all 40. **Design limitation:** with 10 seeds the smallest
  attainable two-sided p is 2/2¹⁰ = 0.00195, so after Holm over 40 comparisons no cell can reach 0.05.
  This was not noticed when the protocol was frozen. The pre-specified primary criterion (intervals) is
  unaffected; the secondary test is reported as uninformative, not as evidence against H1.
- v1 comparison: v1 (5 seeds, 100 streams, ns=3) reported 0.03–0.91% with 38/40 intervals excluding 0.
  The v2 replication with new seeds, new test streams, a common normaliser and a common validation set
  confirms the direction and order of magnitude.

## H2 — headroom of rule switching (confirmatory, pilot-informed; restated by Amendment 1). **Not supported.**
Restated prediction: rule switching cannot improve on SPT by 1% or more; supported in a scenario if the
upper 95% bound of the rollout gain and of the exact gain on solved streams are < 1%; inconclusive where
many streams are unsolved (`v2_h2_headroom.csv`, `v2_table_h2.tex`; stream bootstrap).

| Scenario | Oracle-Rollout gain | Exact gain (solved/200) | SRPT bound (any non-preemptive policy) | H2 |
|---|---|---|---|---|
| A | 0.71 [0.59, 0.84] | 1.55 [1.29, 1.80] (197) | 32.3 | rejected (exact > 1%) |
| L-lo | 0.35 [0.28, 0.43] | 0.55 [0.40, 0.75] (200) | 38.7 | supported |
| L-hi | 0.55 [0.36, 0.87] | 1.65 [1.17, 2.36] (134) | 21.3 | rejected |
| B-in | 0.54 [0.36, 0.79] | 0.94 [0.78, 1.11] (149) | 19.8 | not supported (upper > 1%) |
| B-out | 0.17 [0.07, 0.32] | — (0) | 2.4 | inconclusive (no stream solved) |
| C-in | 0.72 [0.58, 0.89] | 1.29 [1.08, 1.53] (193) | 46.4 | rejected |
| C-tail | 0.75 [0.56, 1.01] | 1.49 [1.19, 1.81] (162) | 75.5 | rejected |
| C-bimodal | 1.16 [0.89, 1.48] | 2.22 [1.77, 2.69] (188) | 60.0 | rejected |
| D-in | 0.57 [0.43, 0.73] | 1.34 [1.07, 1.65] (156) | 34.9 | rejected |
| D-out | 0.71 [0.33, 1.22] | — (0) | 22.4 | inconclusive (rollout upper > 1%) |

Gains are % of SPT mean waiting (positive = better than SPT).
- Under the frozen (pre-amendment) criterion — rollout upper bound < 1% everywhere — H2 also fails
  (C-tail 1.01, C-bimodal 1.48, D-out 1.22).
- The exact gain is 0.55–2.22% on the eight scenarios with solved streams, i.e. 1.6–3.0 times the rollout
  gain on all streams; on the same solved streams it is 1.6–2.2 times the rollout gain. The one-step
  rollout understates the headroom, as the pilot suggested.
- Small-instance check S-hi (ns=11, all 200 solved): exact gain 0.73 [0.44, 1.08]%.
- **Caveat (solved subset).** Exact gains are computed on solved streams only (state budget 100 000).
  Unsolved streams are the more congested ones (SPT mean waiting per job on unsolved vs solved streams:
  L-hi 4.94 vs 2.50, B-in 5.22 vs 2.40, D-in 6.13 vs 2.42, C-tail 8.36 vs 2.86). On the solved subsets the rollout gain is close to its
  value on all streams (A 0.73 vs 0.71; C-in 0.70 vs 0.72; C-bimodal 1.10 vs 1.16) but differs in L-hi
  (0.81 vs 0.55) and B-in (0.42 vs 0.54), so the subset is not representative in every scenario. The exact
  gain on all streams is unknown; the reported values are estimates for the solved subsets.
- The SRPT bound (2–75%) bounds every non-preemptive policy, not rule switching; it is far from attainable
  and is reported as context only.
- **Interpretation.** In seven of ten main scenarios a clairvoyant rule-switching policy gains ≥ 1% over
  SPT. The learned selectors (H1) realise none of it: they are 0.02–0.53% *worse* than SPT. The v1 text
  correctly noted that the hindsight-best fixed rule did not bound rule switching; v2 now measures that
  bound. The oracle uses future arrivals and true processing times. A non-clairvoyant policy cannot
  reach this headroom; how much of it is attainable online remains open.

## H3 — Mixed vs Normal, controlled (confirmatory). **Supported in 18/20 cells; 2 inconclusive.**
TOST at ±0.5% using 90% two-level intervals (`v2_h3_mixed_normal.csv`, `v2_table_h3.tex`).
- DQN: equivalence in all 10 scenarios (differences −0.09 to +0.02%; 90% intervals within [−0.19, 0.11]).
- PPO: equivalence in 8; B-out −0.07 [−0.59, 0.40] and D-out −0.09 [−0.58, 0.35] are **inconclusive**
  (intervals include 0 and cross the margin). These are the scenarios with one high-variance seed in each
  regime (seed range of the excess 0.003–2.59%).
- One equivalent cell (PPO, C-bimodal: +0.12, 90% [0.01, 0.24]) also excludes 0. It is a difference
  smaller than the margin, not evidence of a practically relevant effect.
- Relative to v1: v1 RQ3 found PPO-Mixed slightly better on A (−0.13%) and L-hi (−0.07%). With the
  normaliser and the validation set held constant, v2 finds +0.05 [−0.02, 0.12] (A) and +0.03 [−0.01, 0.07]
  (L-hi), i.e. no advantage of Mixed training. The v1 differences were therefore not robust to new seeds,
  new test streams and the removal of the two confounders. v2 cannot apportion them between these causes.

## H4 — discount factor (exploratory). PPO worse with γ > 0.9; DQN close.
Difference to γ=0.9 (E1 Normal) averaged over the ten main scenarios, in % of SPT; 95% interval; Holm
over six sign-flip tests (`v2_h4_gamma.csv`, `fig_v2_gamma`).

| | γ=0.99 | γ=0.999 | γ=1 |
|---|---|---|---|
| DQN | +0.18 [0.06, 0.33], p_Holm 0.15 | +0.10 [−0.01, 0.26], 0.15 | +0.19 [0.00, 0.41], 0.18 |
| PPO | +0.86 [0.61, 1.12], 0.012 | +1.67 [1.09, 2.32], 0.016 | +0.92 [0.65, 1.21], 0.012 |

- No γ beat γ=0.9 for either algorithm; every γ ≠ 0.9 configuration stayed worse than SPT in every
  main scenario (best checkpoints: DQN 0.06–0.72%, PPO 0.13–2.94%).
- Final checkpoints are much less stable for γ ≥ 0.99 (up to +57.6% for one DQN γ=1 cell, +15.2% for
  PPO γ=0.99), so best-validation selection matters more for long horizons.
- **Confounders, stated in the protocol:** (i) γ=0.9 keeps the v1 hyperparameters (larger v1 grid);
  γ ≠ 0.9 re-tuned only the learning rate on a 3-point grid with 2 seeds at 150k steps. (ii) Four of six
  selected learning rates lie on a grid edge (DQN γ=0.999 and 1: 1e-3, upper; PPO γ=0.999 and 1: 1e-4,
  lower), so better values may exist outside the grid. H4 therefore shows that γ > 0.9 did not help
  *under this tuning budget*; it does not show that long horizons are inherently harmful.

## H5 — processing-time uncertainty
**H5(a) (confirmatory): supported.** On A, the excess of FIFO and EDD over SPT-on-estimates decreases
monotonically in σ (`v2_h5_noise_rules.csv`, `fig_v2_noise`):

| σ | 0 | 0.25 | 0.5 | 1 |
|---|---|---|---|---|
| FIFO | 100.8 [94.3, 107.2] | 91.7 [85.1, 98.4] | 84.9 [76.8, 93.4] | 59.0 [53.4, 65.1] |
| EDD | 33.6 [28.9, 38.5] | 30.6 [25.7, 35.7] | 27.8 [21.8, 34.1] | 19.2 [14.9, 24.4] |

SPT on estimates remains the best fixed rule even at σ=1 (HRRN 13.0% worse). Adjacent-σ intervals
overlap. The monotone trend is the pre-specified criterion, not pairwise significance.

**H5(b) (exploratory).** Selectors trained under σ=0.5 (E5) did not beat SPT on any noise set:
DQN-Noisy 0.11–0.23%, PPO-Noisy 0.25–1.51% worse. Over the same sets the rollout oracle gains 0.67–6.27%
and the exact oracle 1.43–8.53% (A-s1). Under noise, the oracle's advantage comes largely from its
knowledge of the true processing times, which no deployable selector has. POST-HOC descriptive
observation: on the noise sets, the Normal-trained (σ=0) selectors were not worse than the Noisy-trained
ones (DQN-Normal 0.01–0.12%, PPO-Normal 0.08–0.35%). Training under noise brought no benefit here.

## POST-HOC: rule choice at distinguishing decisions (`scripts/v2/posthoc_rule_shares_v2.py`)
Designed after the test results. Ten main scenarios, best checkpoints, pooled over seeds; decisions with
≥ 2 distinct candidate jobs (`analysis/v2/posthoc_rule_shares_v2.csv`).

| Method | FIFO | SPT | EDD |
|---|---|---|---|
| Oracle-Rollout | 1.2% | 98.5% | 0.4% |
| DQN-Normal / Mixed | 0.4% / 0.4% | 94.0% / 93.0% | 5.6% / 6.6% |
| PPO-Normal / Mixed | 1.2% / 1.7% | 89.0% / 85.4% | 9.8% / 13.0% |

The oracle deviates from SPT rarely (1.5% of distinguishing decisions, mostly to FIFO). The learned
selectors deviate about 4 (DQN) to 10 (PPO) times as often, mostly to EDD. Their deviations do not pay. This describes the
policies; it does not establish why they fail to find the oracle's deviations. Possible reasons: the
observation lacks the look-ahead the oracle uses, and the reward signal of a single deviation is small
relative to stream noise.

## Multiplicity and scope
- H1 and H4 use Holm within each family; H3 is intersection–union (no adjustment); intervals are pointwise.
- Seventeen test sets × many methods were evaluated once; no test result was used to select anything.
- Code version: 106 runs carry code hash `0c63e621…`, 14 (all started 15:45:11) `d3486f16…`. The only
  difference is `src/dispatch/baselines_v2.py` (the SRPT bound added in Amendment 1 at 15:45:27), which
  the training code does not import. Verified by recomputing the hash with the earlier file version.
