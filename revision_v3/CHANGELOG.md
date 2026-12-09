# Changelog — Revision v3

All v1 (`results/`, `analysis/` top level) and v2 (`results_v2/`, `analysis/v2/`, `revision_v2/`) data are
unchanged. New outputs live in `results_v3/`, `analysis/v3/`, `figures/v3/`, `configs/v3/`, `revision_v3/`.
No implementation error affecting v1/v2 results was found, so nothing was archived or re-run.

## Code
* `src/dispatch/oracles_v3.py` — independent exact DP (with policy), replay, action values, SRPT schedule,
  brute-force non-preemptive optimum, privileged-information helper.
* `src/dispatch/online_v3.py` — threshold selector, linear contextual bandit, classifier selector, oracle
  labelling.
* `src/dispatch/workload.py` — new namespace constant `NS_TEST_V3 = 12`.
* `scripts/v3/` — `check_v2_inequalities.py`, `verify_exact_replay.py`, `parta.py`, `privileged_v3.py`,
  `privileged_analysis.py`, `deviation_v3.py`, `deviation_analysis.py`, `partb.py`, `eval_v3.py`,
  `analyze_v3.py`, `table_scenarios.py`, `tables_v3.py`, `figures_v3.py`, `build_all.py`.
* `tests/test_v3_oracles.py` — 45 tests.

## Experiments
* Part A (post-hoc, v2 data): A1 oracle verification, A2 coverage, A3 matched subsets, A4 equivalence-margin
  sensitivity, A5 interval precision, A6 privileged information, A7 deviation analysis.
* Part B (prospectively specified, protocol v3 + Amendment 1): TS, CB, CB-ext, IL (4 models) tuned on
  training/validation streams; v3 test namespace (12) evaluated once, incl. re-evaluation of the 40 v2 E1
  models, fixed rules, HRRN, Oracle-Rollout and exact headroom.

## Manuscript (`paper/main.tex`)
* Title, date, abstract (~250 words) rewritten.
* "pre-registered" → "prospectively specified protocol committed to the repository (no external registry)".
* Exact oracle: bounds attainable improvement only within the three-rule action space and only on solved
  streams; Oracle-Rollout is a lower bound on that headroom, not an upper bound (abstract, §v2, discussion,
  limitation x, conclusion).
* SRPT bound derivation W = Σ(C − a − p).
* Three objectives distinguished (discounted training return, undiscounted total waiting, stream-averaged
  mean waiting); `tab:obj` caption corrected; zero-job / zero-decision streams.
* Conditional-Poisson wording for the arrival process.
* E-numbering explained (E3 never defined; E4 = S-hi); tabular selector and aging-SPT reported.
* v2 rule-choice paragraph corrected (rule-level vs job-level comparison was invalid).
* Restored three qualifications lost in commit 69e827b (test-log record, Wang & Usher abstract-only,
  short-queue cost claim now backed by a counterfactual analysis).
* New Section "Revision v3" with Tables `tab:cov`, `tab:eqs`, `tab:priv`, `tab:v3online` and Figures
  `fig:v3matched`, `fig:v3dev`, `fig:v3online`; appendix Tables `tab:shu`, `tab:il`.
* `tab:v2h1` caption: third decimal for the 0.00 lower bound.
* Table 1 generated from CSV (`analysis/v3/table_scenarios.tex`).
* Related work: hyper-heuristics, automated rule design, online scheduling lower bound, clairvoyance
  terminology, rollout, privileged information, DAgger, contextual bandits, Huang & Lin (2025); narrowed gap
  statement; TOST and Holm citations.
* Discussion: clairvoyant headroom vs rollout gain vs online gain; limitations xii–xiii; cautious conclusion.
* Reproducibility paragraph points to the commit and checksums; provenance table extended.

## Bibliography
* 12 verified entries appended to `literature/references.bib` (Group 6).
