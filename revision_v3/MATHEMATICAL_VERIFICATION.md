# Mathematical Verification (revision v3)

Every statement below is checked either by proof or by code; the code location and the empirical check are
given. Notation: a stream is a fixed realisation of arrivals a_i, true processing times p_i, scheduler
information p̂_i (= p_i under exact information) and due dates d_i; W = Σ_i (s_i − a_i) is total waiting.

## 1. Objectives and metrics

Three objectives must be distinguished.
1. **Discounted per-decision training return** Σ_k γ^k r_k with r_k = −(1/C)∫_{τ_k}^{τ_{k+1}} Q(t)dt,
   γ = 0.9 for all E1 models. For γ < 1 this is a different objective; its optimal policy need not minimise W.
2. **Undiscounted total-waiting objective** E[W]. The undiscounted return is G = −(W − W_pre)/C with W_pre
   policy-independent, so maximising E[G] ⇔ minimising E[W] (`tests/test_sim.py`, return identity tests).
3. **Stream-averaged mean waiting** (primary evaluation metric) (1/n) Σ_j W_j/N_j.

On a fixed population of n streams with job counts N_j (identical for all policies, because jobs are never
dropped):
- mean total waiting  M_tot = Σ_j W_j / n,
- job-weighted mean waiting  M_job = Σ_j W_j / Σ_j N_j = M_tot · n / Σ_j N_j.

The factor n/Σ_j N_j does not depend on the policy, so the relative difference between two policies is
identical under M_tot and M_job. This is why Table `tab:obj` reports one column for both. The
stream-averaged metric weights streams by 1/N_j and is not a policy-independent rescaling of the other two.
**Correction (manuscript):** the caption of `tab:obj` called the job-weighted metric "the training
objective". It is the *undiscounted total-waiting objective*; the E1 models were trained on the discounted
return (1).

Edge cases: no test or validation stream had N_j = 0 (minimum N_j over all v2 sets is far above 0; with
T_arr = 300 and λ ≥ 0.65, P(N = 0) = e^{−195}). A stream with zero decision epochs has W = W_pre for every
policy; it contributes identical values to all methods and was never observed in the v2 test sets (minimum
number of decision epochs per stream ≥ 29 on the main sets, `analysis/v3/check_v2_inequalities.csv`; S-hi
has streams with a single decision). Training streams without a decision epoch would be skipped; none
occurred (v1/v2 training logs).

## 2. Exact oracle (dynamic programme over rule sequences)

**Claim.** `baselines_v2.exact_oracle` returns min over all sequences in the rule-switching action space R of
W, where R(x) is the set of distinct jobs selected by FIFO, SPT and EDD (on p̂) at decision state x.

**State sufficiency.** A decision epoch occurs only when the server is idle and ≥ 2 jobs wait
(`DispatchSim.advance`). Job attributes (a, p, p̂, d) are static. The future evolution after choosing job j is a
deterministic function of (t, set of waiting jobs, index of the next arrival): the running job is none, all
jobs with index ≥ next_arr have not arrived, and every waiting job's waiting so far is already accounted in
the accumulated integral. The cost-to-go (additional ∫Q dt) is therefore a function of this key, and
memoisation on it is exact.

**Floating point.** Keys use the exact float time; two states are merged only if their times are
bit-identical. Rounding can only *prevent* merging of equivalent states (more DP states), never merge
different ones. No approximate state merging is used, so "exact" is justified, subject only to the
floating-point accuracy of the simulator itself (the same arithmetic as all other methods).

**Other items checked.** Simultaneous events and their order are inside `advance()` and identical for all
methods; queue order does not matter because the key uses a frozenset and the rules break ties by (a, id);
duplicate rule choices are merged (`dict.fromkeys(candidates)`); automatic single-job dispatch happens inside
the transition; terminal states return 0 additional waiting; W_pre before the first decision is added once;
the budget raises an exception and the stream is recorded as unsolved (never assigned a value).

**Verification.**
| check | result |
|---|---|
| DP = exhaustive enumeration (`exact_oracle_bruteforce`) = independent re-implementation (`oracles_v3.exact_oracle_policy`) on 40 small instances incl. noisy estimates, bursts, integer arrival times with simultaneous events and ties in p and d (`tests/test_v3_oracles.py`) | equal to 1e-9 |
| replay of the returned optimal sequence in a fresh simulator | equal to 1e-9 (tests); on 150 real solved v2 streams (10 per set): max abs. difference 3.6e-12, identical number of DP states (`analysis/v3/exact_replay_check.csv`) |
| W_Exact ≤ W_Rollout, W_SPT, W_FIFO, W_EDD and ≤ 5 random rule sequences | holds in all tests; 0 violations of W_Exact ≤ W_SPT on all 2 677 solved v2 streams, and of W_Exact ≤ W_Rollout, W_FIFO, W_EDD on the 2 477 solved streams of the 17 sets with policy evaluations (`analysis/v3/check_v2_inequalities.csv`) |
| budget exhaustion | raises; stream recorded as unsolved |
| exact action values consistent with the DP value; exact continuation ≤ SPT continuation for every action | holds (tests) |

**Interpretation (correction).** On a solved stream, every policy whose decisions lie in R — fixed rules,
learned selectors, Oracle-Rollout and any non-clairvoyant selector over the same rules — realises one
sequence in R, so W_Exact ≤ W_π pathwise and in expectation over solved streams. The exact gain is therefore
an **upper bound on the improvement over SPT attainable within R** on solved streams. It is **not** the
unrestricted scheduling optimum: schedules outside R (other job orders, inserted idleness) can be better.
The unrestricted non-preemptive optimum (brute force over job orders, `nonpreemptive_optimum_bruteforce`)
satisfies W_LB ≤ W_NP-opt ≤ W_Exact in all small test instances. Under noisy estimates R is defined on p̂;
the exact oracle with candidates on true p ("Exact-True", A6) has a different action space and is not a bound
for the online selectors.

## 3. Oracle-Rollout

**Claim 1: W_Rollout ≤ W_SPT on every stream.** Let π_k be "follow Oracle-Rollout for the first k decisions,
then SPT", and V_k its total waiting (deterministic on a fixed stream). V_0 = W_SPT and V_K = W_Rollout. At
decision k+1 both π_k and π_{k+1} are in the same state; π_{k+1} chooses the job minimising "this job, then
SPT", a set that contains SPT's own job, so V_{k+1} ≤ V_k. Hence W_Rollout ≤ W_SPT. Implementation: SPT is
evaluated first and another job is taken only if it is better by more than 1e-12, so ties keep SPT.
Empirically: 0 violations on all 3 400 v2 streams with Rollout results.

**Telescoping identity.** W_SPT − W_Rollout = Σ_k [Q^SPT(x_k, j_SPT) − Q^SPT(x_k, j_k)] over the oracle
trajectory, where Q^SPT is the SPT-continuation cost. This decomposes the total improvement exactly into
one-step advantages at the deviation decisions; verified numerically (A7, `results_v3/raw/deviation`).

**Claim 2 (correction): Oracle-Rollout is not an upper bound.** W_Exact ≤ W_Rollout always, and W_Exact ≤
W_online for every online policy in R, but there is no general order between W_Rollout and the best
non-clairvoyant policy: Oracle-Rollout uses future information (which can make it better than any online
policy) but is only a one-step improvement of SPT (which can make it worse than a good online policy on some
streams). It is an **achievable clairvoyant reference**. The v2 sentence "both oracles are clairvoyant, so
they bound … the gain attainable online" was wrong for Oracle-Rollout and is corrected.

**Consequence for unsolved streams.** Because W_Exact ≤ W_Rollout per stream, the rollout gain is a lower
bound on the exact (within-R) gain also on unsolved streams; e.g. on B-out and D-out the within-R headroom is
at least 0.17% and 0.71% (rollout, all 200 streams), its size beyond that is unknown.

## 4. SRPT relaxation

For a preemptive schedule a job may wait again after its first start, so its waiting is
W_i = C_i − a_i − p_i (flow time minus processing), and W_LB = Σ_i (C_i^SRPT − a_i − p_i). Preemptive SRPT
minimises total flow time Σ(C_i − a_i) on one machine with release dates (Schrage 1968); Σ p_i is
schedule-independent and every non-preemptive schedule is a feasible preemptive one, so W_LB ≤ W of every
non-preemptive schedule and G_UB = 1 − W_LB/W_SPT bounds the improvement of *any* non-preemptive policy.

Code (`baselines_v2.srpt_lower_bound`): remaining times are kept in a heap; a job runs until it completes
or the next arrival; at an arrival the remaining time is reduced by the elapsed time and re-inserted, so all
preemption intervals are accounted by C_i − a_i − p_i. Checks: hand-computed cases incl. a job preempted twice
(`test_srpt_hand_computed`), independent re-implementation `oracles_v3.srpt_total_waiting` equal on all test
instances, W_LB ≤ brute-force non-preemptive optimum ≤ W_Exact on small instances, 0 violations of W_LB ≤
W_Exact (solved v2 streams) and W_LB ≤ W_HRRN (all v2 streams). W_SPT > 0 on every v2 stream, so the ratio
is always defined. The bound is computed on the same stream (true p). It is a relaxation: a large G_UB does
not mean that a comparable improvement is attainable without preemption.

## 5. Exact sign-flip test (H1 secondary test)

With S = 10 seeds the exact two-sided test enumerates 2^10 sign vectors; the observed statistic is always in
the null set with its mirror image, so p_min = 2/2^10 = 0.001953125. Holm's first step compares the smallest
of m = 40 p-values with α/m = 0.00125 < p_min, so no hypothesis can be rejected at family-wise α = 0.05;
the Holm-adjusted value of the smallest p is 40 · p_min = 0.078125, which is the reported 0.078. Validity
assumptions: under H0 the per-seed statistics are symmetric about 0 and independent across seeds
(independently seeded training runs, so sign-exchangeable). The test is conditional on the 200 test
streams (it does not resample streams), whereas the primary two-level bootstrap resamples both seeds and
streams. A non-rejection here is neither evidence of equivalence nor of no effect.

## 6. Equivalence testing (H3)

Declaring equivalence when the 90% interval lies inside (−M, M) is the interval form of two one-sided tests
at α = 0.05 (TOST). The margin M = 0.5% of SPT mean waiting was fixed in protocol v2 from the v1 seed-to-seed
variability (power check, protocol v2 §9); it is not an industrial acceptance threshold. Equivalence is
pointwise per cell; 18/20 equivalent cells is not a simultaneous equivalence statement. Sensitivity to M is
reported post-hoc (A4).
