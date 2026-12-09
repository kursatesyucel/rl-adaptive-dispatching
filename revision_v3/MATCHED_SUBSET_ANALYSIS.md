# Matched-Subset Analysis (revision v3, Part A3)

Status: **post-hoc**, v2 test data. Script `scripts/v3/parta.py` (A3) → `analysis/v3/a3_matched_subsets.csv`;
figure `figures/v3/fig_v3_matched.{pdf,png}` (`scripts/v3/figures_v3.py matched`).

## Design

For every scenario three populations are formed, **with the same streams in numerator and denominator**
for every method:

* **A – all** 200 streams (as in v2 H1);
* **B – solved** streams (exact DP finished; exact value available);
* **C – unsolved** streams.

Per population: rel_to_spt = 100·(W̄_m/W̄_SPT − 1) (ratio of means of per-stream mean waiting; learned
selectors averaged over 10 seeds), rel_to_exact (B only), and capture = (W̄_SPT − W̄_m)/(W̄_SPT − W̄_Exact)
(B only). 95% two-level (seed × stream) bootstrap, B = 10,000. Capture is 1 for the exact oracle, 0 for
SPT, negative for methods worse than SPT.

## Results (main scenarios, % relative to SPT, positive = worse)

| Population | DQN (2 regimes) | PPO (2 regimes) | Oracle-Rollout | Exact |
|---|---|---|---|---|
| A – all | +0.02 … +0.22 | +0.09 … +0.53 | −1.16 … −0.17 | n/a |
| B – solved | +0.04 … +0.22 | +0.11 … +0.30 | −1.10 … −0.35 | −2.22 … −0.55 |
| C – unsolved | +0.02 … +0.23 | −0.03 … +0.53 | −1.59 … −0.17 | n/a |

On B (solved): learned selectors are 0.6–2.6% above the exact optimum; capture −0.48 … −0.03
(DQN −0.10 … −0.03, PPO −0.48 … −0.07); Oracle-Rollout captures 0.45–0.64; Oracle-BestFixed 0.00–0.01.

## Conclusions

1. H1 (learned selectors worse than SPT) holds on all three populations; it is not an artefact of the
   unsolved, congested streams.
2. The comparison "learned selectors vs exact headroom" in v2 used different populations (all streams for
   the selectors, solved streams for the exact gain). On the matched solved population the conclusion is
   unchanged: capture ≤ 0 for every learned configuration.
3. For B-out and D-out no matched comparison with the exact optimum is possible; the figure shows no
   value there (no zero bars).
