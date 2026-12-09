# Statistical Validation Report (revision v3, Parts A4–A5 and H6–H9)

## 1. Sign-flip test resolution (v2 H1 secondary test)

With k = 10 seeds the exact seed-level sign-flip test has 2^10 = 1024 sign patterns. The smallest
attainable two-sided p is p_min = 2/2^10 = 0.001953. Holm adjustment over m = 40 cells multiplies the
smallest p by 40: 40 · p_min = 0.078125. Hence **no cell can reach adjusted p < 0.05**, whatever the data;
all 40 cells attained this floor (adjusted p = 0.078). The manuscript states this and bases H1 on the
pre-specified primary bootstrap intervals. Verified: `MATHEMATICAL_VERIFICATION.md` §5.

## 2. Equivalence margin (H3)

Pre-specified margin ±0.5% of SPT mean waiting. Rationale (protocol v2 §2): smaller than every v1
difference discussed as practically relevant (largest 0.87%), and about ten times the expected median 95%
half-width with ten seeds. Post-hoc sensitivity (`analysis/v3/a4_equivalence_sensitivity.csv`,
`a4_equivalence_summary.csv`, manuscript Table `tab:eqs`), TOST with 90% two-level intervals:

| Margin | DQN equiv./inconcl. | PPO equiv./inconcl. |
|---|---|---|
| ±0.10% | 8 / 2 | 2 / 8 |
| ±0.25% | 10 / 0 | 8 / 2 |
| ±0.50% (pre-specified) | 10 / 0 | 8 / 2 |
| ±1.00% | 10 / 0 | 10 / 0 |

No cell was declared *different* at any margin. Status: the 18/20 result is unchanged between ±0.25% and
±0.5%; it is margin-dependent below ±0.25%.

## 3. Interval rounding (A5)

`analysis/v3/a5_interval_precision.json`. Among the 40 H1 cells one lower bound displays as 0.00: DQN-Normal
on B-out, lo = 0.0047 (> 0). The manuscript caption now gives the third decimal. In the v2 noise cells
(H5b, exploratory) seven lower bounds are ≤ 0 (minimum −0.066); four noise-cell bounds display as 0.00
(three positive, DQN-Normal A-s0.5 lo = −0.0034). These cells are not part of H1.

## 4. v3 confirmatory hypotheses (v3 test set, namespace 12; `analysis/v3/v3test_numbers.json`)

| Hyp. | Statement | Result | Status |
|---|---|---|---|
| H6 | every DQN/PPO configuration worse than SPT in every main scenario (95% interval > 0) | 40/40 cells; 0.025–0.565%; min lower bound 0.0019 | supported |
| H7 | TS equivalent to SPT within ±0.5% (90% interval) in all 10 scenarios | 10/10; point estimates −0.012 … +0.009% | supported |
| H8 | no online method captures ≥ 25% of the exact gain on solved streams (scenarios with ≥ 50 solved) | max capture 0.012 (IL-LogReg, C-bimodal); 8 scenarios | supported |
| H9 (expl.) | best IL validation PR-AUC above prevalence | 0.136 (MLP) vs 0.036 | supported |

H8 numbers include IL-HGB once its evaluation is complete (see ONLINE_BASELINES_REPORT).

## 5. Gains and ratios

All gains are ratios of means of per-stream mean waiting on the same streams. Capture ratios use the same
streams in numerator and denominator (solved streams). Intervals are pointwise; no simultaneous coverage
is claimed. All Part A analyses are post-hoc.
