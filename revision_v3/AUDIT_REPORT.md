# Phase 0 — Independent Audit of Revision v2 (revision v3)

Audited state: commit 69e827b (manuscript `paper/main.tex`, "December 2026 — revision v2", 26 pages) and the
v2 repository (`results_v2/`, `analysis/v2/`, `revision_v2/`). Every reviewer concern of the v3 review was
checked independently; findings that were not supported by evidence are marked as such.

Classes: **ME** confirmed mathematical error · **IE** confirmed implementation error · **SL** statistical
limitation · **RO** reporting omission/error · **ML** methodological limitation · **EXT** optional extension ·
**NS** reviewer concern not supported by evidence.

| # | Finding | Class | Evidence / location | Action in v3 |
|---|---|---|---|---|
| 1 | Limitation (x): "Both oracles are clairvoyant, so they bound, but do not estimate, the gain attainable online." Oracle-Rollout is not a bound; only the exact oracle bounds attainable improvement, and only within the rule-switching action space on solved streams. | ME | `main.tex` §Scope and Limitations (x); `MATHEMATICAL_VERIFICATION.md` §3 | corrected throughout (abstract, §7, discussion, limitations, conclusion) |
| 2 | Exact DP oracle: state key (t, queued set, next arrival) is sufficient; no approximate merging; duplicates, terminal states, auto-dispatch, budget handled correctly. | NS (verified correct) | `baselines_v2.exact_oracle`; `tests/test_v3_oracles.py` (DP = enumeration = independent DP = replay on 40 instances); 150 real streams replayed (max diff 3.6e-12); 0 inequality violations on 2 677 solved streams | verification documented; no re-computation needed |
| 3 | SRPT bound: waiting computed as Σ(C − a − p), all preemption intervals counted; valid relaxation. | NS (verified correct) | `baselines_v2.srpt_lower_bound`; hand cases incl. a job preempted twice; independent re-implementation; W_LB ≤ brute-force non-preemptive optimum ≤ W_Exact | derivation added to the paper |
| 4 | Table `tab:v2h2` gives exact gains on solved streams without per-scenario coverage, and the solved/unsolved difference is reported for one scenario only. | RO | `analysis/v3/a2_coverage.csv`, `a2_solved_vs_unsolved.csv` | coverage table added; solved vs unsolved characteristics reported |
| 5 | Population mismatch: §7 contrasts the exact gain on solved streams (0.55–2.22%) with the learned selectors' excess on all 200 streams (0.02–0.53%). | RO | `main.tex` §7 H2 paragraph, Discussion | matched-subset analysis (all/solved/unsolved, same streams and denominator) |
| 6 | Rollout gain is a per-stream lower bound on the within-R gain, also on unsolved streams; the v2 text says "the gain on all streams is therefore not known" without this bound. | RO | `MATHEMATICAL_VERIFICATION.md` §3 | stated (e.g. B-out ≥ 0.17%, D-out ≥ 0.71%) |
| 7 | Noise experiments: the oracle's advantage mixes future-arrival and true-processing-time information. | ML | §7 H5 | A6 diagnostics: SPT-True, Rollout-True, Exact-True with explicit information table |
| 8 | Caption of `tab:obj` calls the job-weighted metric "the training objective"; E1 models were trained with γ = 0.9. | RO | `main.tex` `tab:obj` caption | three objectives distinguished |
| 9 | Exact seed-level sign-flip test cannot reject at FWER 0.05 with 10 seeds and 40 cells (p_min = 0.001953 > 0.05/40). | SL | `MATHEMATICAL_VERIFICATION.md` §5 | explained; bootstrap intervals primary (as pre-specified) |
| 10 | Equivalence margin ±0.5% lacks a stated rationale; no sensitivity. | SL | protocol v2 §9 (rationale exists there) | rationale stated; post-hoc sensitivity ±0.10/0.25/0.50/1.00% |
| 11 | `v2_table_h1.tex` shows a lower bound "0.00" (DQN-Normal, B-out: 0.0047) while the text states all intervals lie above zero. | RO | `analysis/v3/a5_interval_precision.json` | 3-decimal reporting for bounds below 0.005 |
| 12 | v2 Tabular selector and Aging-SPT were tuned (validation) to exactly SPT but are not mentioned in the manuscript. | RO | `configs/v2/baselines_tuned.json`, protocol v2 §5 | reported |
| 13 | v2 post-hoc rule-choice analysis compares the oracle's *job-level* deviation rate (1.5%) with the learned selectors' *rule-level* non-SPT share (6–15%), which also counts FIFO/EDD choices that select SPT's own job. The "four to ten times as often" statement is not a like-for-like comparison. | RO (found in this audit) | `scripts/v2/posthoc_rule_shares_v2.py`; `analysis/v3/a7_common_state_summary.csv` | replaced by job-level common-state comparison |
| 14 | The tone revision of commit 69e827b removed three qualifications: (a) no log shows that the unit tests passed *before* training; (b) only abstracts of Wang & Usher were accessible; (c) it asserted that "a non-SPT choice at a short queue costs little" as fact. | RO (regression) | `git show 69e827b -- paper/main.tex` | (a) and (b) restored; (c) now supported by a counterfactual analysis and stated with its approximation |
| 15 | "pre-registered" is used, but the protocols were frozen only in the project repository (git commits), not on an external registry. | RO | commits 4ffcf9a (protocol v2, 15:21:52), 1d713b2 (Amendment 1, 15:45:40); first v2 run 15:45:11, first v2 test evaluation 15:48:47, headroom 16:10–16:49 | terminology changed to "prospectively specified protocol, frozen in commit …" |
| 16 | Experiment identifiers E1, E2, E5 appear; E3 was never defined in protocol v2, E4 denotes the S-hi exact-oracle instances (Amendment 1). No unexecuted experiment is hidden. | RO | protocol v2 table §4, Amendment 1 item 3 | explained in the paper |
| 17 | Workload generator: with random burst start/duration/multiplier the arrival process is piecewise-constant-rate Poisson *conditionally* on these parameters. | RO | `main.tex` §4 | wording corrected |
| 18 | Abstract is long (about 360 words of source text including LaTeX markup) and mixes v1/v2 protocol detail. | RO | `main.tex` abstract | rewritten (~240 words) |
| 19 | Novelty sentence "To our knowledge, no study…" partly overlaps Heger et al. (2020) and single-machine rule selection (Wang & Usher 2004; Huang & Lin 2025). | RO | `revision_v3/LITERATURE_VERIFICATION_REPORT.md` | narrowed |
| 20 | Table 1 (scenario statistics) values were typed into `main.tex`; the reproducibility section names no commit. | RO | provenance table | table generated from CSV; commit hash added; `scripts/v3/build_all.py` |
| 21 | The headroom of rule switching is not attainable online by construction of the oracles; a simpler non-clairvoyant adaptive baseline had not been compared. | EXT | — | Part B: threshold selector, contextual bandit, imitation of Oracle-Rollout, on a new test namespace |
| 22 | Online stochastic rollout, larger-seed replication, observation ablation. | EXT | — | deferred with justification (`FINAL_REVIEW.md`) |

No confirmed implementation error affecting any stored v1 or v2 result was found; therefore no v1/v2
experiment had to be archived and re-run. One implementation error occurred in new v3 code during this audit
(evaluation order in the new independent DP); it was caught by the new tests before any use.
