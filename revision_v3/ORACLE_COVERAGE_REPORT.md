# Oracle Coverage Report (revision v3, Part A2)

Status: **post-hoc**. Script: `scripts/v3/parta.py` (A2). Outputs: `analysis/v3/a2_coverage.{csv,tex}`,
`analysis/v3/a2_solved_vs_unsolved.csv`, manuscript Tables `tab:cov`, `tab:shu`.

Definitions: a stream is *solved* if the exact DP finished within 10^5 memoised states. Gains are
ratio-of-means of per-stream mean waiting, relative to SPT, in %.

## 1. v2 test sets

| Set | streams | solved | cov. % | SPT mean wait solved | unsolved | exact gain (solved) | rollout gain solved | rollout gain all |
|---|---|---|---|---|---|---|---|---|
| A | 200 | 197 | 98.5 | 1.72 | 4.90 | 1.55 | 0.73 | 0.71 |
| L-lo | 200 | 200 | 100 | 1.09 | – | 0.55 | 0.35 | 0.35 |
| L-hi | 200 | 134 | 67.0 | 2.50 | 4.94 | 1.65 | 0.81 | 0.55 |
| B-in | 200 | 149 | 74.5 | 2.40 | 5.22 | 0.94 | 0.42 | 0.54 |
| B-out | 200 | 0 | 0 | – | 21.44 | – | – | 0.17 |
| C-in | 200 | 193 | 96.5 | 2.02 | 6.49 | 1.29 | 0.70 | 0.72 |
| C-tail | 200 | 162 | 81.0 | 2.86 | 8.36 | 1.49 | 0.77 | 0.75 |
| C-bimodal | 200 | 188 | 94.0 | 2.48 | 4.70 | 2.22 | 1.10 | 1.16 |
| D-in | 200 | 156 | 78.0 | 2.42 | 6.13 | 1.34 | 0.67 | 0.57 |
| D-out | 200 | 0 | 0 | – | 9.45 | – | – | 0.71 |
| A-s0 / s0.25 / s0.5 / s1 | 200 each | 196/194/192/194 | 96–98 | | | 1.43/2.30/4.56/8.53 | | 0.67/1.27/3.11/6.27 |
| L-hi-s0.5 | 200 | 137 | 68.5 | 2.80 | 5.43 | 5.50 | 3.42 | 3.10 |
| B-out-s0.5 | 200 | 0 | 0 | – | 24.42 | – | – | 0.81 |
| C-in-s0.5 | 200 | 185 | 92.5 | 2.17 | 5.84 | 4.16 | 2.77 | 2.49 |
| S-hi (E4) | 200 | 200 | 100 | 1.63 | – | 0.73 | – | – |

No bar or value of zero is reported for B-out/D-out exact gains: they are *not computed*, not zero.

## 2. Solved versus unsolved streams

Unsolved streams are systematically more congested (main scenarios): realised load 0.93–1.20 versus
0.65–0.91 on solved streams, mean queue length two to three times higher, SPT mean waiting 1.9–3.2 times
higher. Full table: `analysis/v3/a2_solved_vs_unsolved.csv` (also number of jobs, decisions, maximum queue,
processing-time CV, burst parameters, median DP state count).

**Consequence.** The v2 exact gains (0.55–2.22%) describe the less congested part of each scenario. They
must not be read as scenario-level headroom. Scenario-level statements use the rollout gain on all
streams, which is a lower bound on the within-rule headroom.

## 3. S-hi definition

S-hi (`configs/v2/scenarios_v2.yaml`, set `small`): 200 streams in namespace 11 with the normal-traffic
specification except T_arr = 40 (instead of 300) and arrival rate 0.95 (instead of 0.8); on average 37.6
jobs and 22.1 decision epochs per stream, realised load 0.94, median 118 DP states. It was designed so that
the DP solves every stream (protocol v2, E4). It is used only
to compare exact and rollout decisions and to check the oracle, not as a test scenario of the selectors.

## 4. v3 test set (namespace 12)

Coverage on the v3 test set: A 198, L-lo 200, L-hi 130, B-in 157, B-out 0, C-in 194, C-tail 175,
C-bimodal 184, D-in 157, D-out 0 (of 200); exact gains on solved streams 0.66–2.18%
(`analysis/v3/v3test_coverage.csv`). The pattern replicates v2.
