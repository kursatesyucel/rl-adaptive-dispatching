# Oracle Validation Report (revision v3, Part A1)

Status: **post-hoc verification of v2 code; no v2 result changed.**

## 1. What was checked

| Check | Method | Result | Evidence |
|---|---|---|---|
| Exact DP = exhaustive enumeration | Independent re-implementation (`src/dispatch/oracles_v3.py`) compared with brute-force enumeration of all rule sequences on small random streams | identical on every case | `tests/test_v3_oracles.py` |
| v3 DP = v2 DP | Both implementations on 150 v2 test streams (all main and noise sets, smallest-to-largest) | values and state counts identical (max abs diff 0) | `analysis/v3/exact_replay_check.csv` (`W_v2`, `W_v3`, `nodes_v2`, `nodes_v3`) |
| Replay of the DP policy | The DP's chosen rule at every decision state is replayed in the simulator | replayed W equals DP value; max abs diff ≈ 3.6e-12 (float round-off) | same file, `W_replay`, `abs_diff` |
| Ordering inequalities | On every solved v2 stream: W_Exact ≤ W_Rollout ≤ W_SPT, W_Exact ≤ W_FIFO, W_Exact ≤ W_EDD; W_SRPT ≤ W_Exact; W_SRPT ≤ W_HRRN | **0 violations** on 2,677 solved streams (18 sets) | `analysis/v3/check_v2_inequalities.csv` |
| SPT in headroom files = SPT test runs | stream-by-stream comparison | all sets match | same file, `spt_match_headroom` |
| SRPT relaxation | hand-computed cases incl. a job preempted twice ([0,1,3],[4,1,0.5] → W = 1.5) and [0,1],[3,1] → C = [4,2], W = 1 | correct | `tests/test_v3_oracles.py` |
| Budget handling | stream exceeding the state budget raises `Budget` and is counted unsolved | correct | tests |
| Zero-decision stream | W equals W_pre for all policies | correct | tests |

## 2. A bug found during v3 (not in v2)

The first v3 re-implementation read `c.wait_integral` before calling `step_job` (Python evaluates the
expression left to right), which produced wrong values and 32 failing tests. It was fixed before any v3
result was produced. The v2 implementation evaluates in the correct order; the identity check above
confirms that v2 values are correct.

## 3. Interpretation (corrected wording)

* The exact DP gives the minimum total waiting over all sequences of FIFO/SPT/EDD choices with full
  knowledge of the stream. It is an **upper bound on the improvement over SPT attainable by any selector
  over the same three rules, on the solved streams only**. It is **not** the unrestricted non-preemptive
  optimum, and it is not an estimate of what an online policy can achieve.
* Oracle-Rollout is a feasible clairvoyant policy in the same action space. Policy improvement gives
  W_Rollout ≤ W_SPT per stream, and W_Exact ≤ W_Rollout per stream, so **the rollout gain is a lower bound
  on the within-R headroom on every stream**, including unsolved ones. Oracle-Rollout is therefore not an
  upper bound on anything; v2 wording suggesting this was removed (manuscript Section 6/7, Limitations x).
* SRPT (preemptive) gives W_LB ≤ W_π for every non-preemptive policy π (derivation in
  `MATHEMATICAL_VERIFICATION.md` §4 and in the manuscript).

## 4. S-hi (E4)

On the 200 small high-load instances all streams were solved; exact and rollout decisions agreed at 99.0%
of decision states (exact deviation rate 2.0%, rollout 2.5%; correlation of one-step advantages 0.66;
`analysis/v3/a7_numbers.json`).
