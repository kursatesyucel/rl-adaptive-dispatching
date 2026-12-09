# Post-hoc additions v1.1 (written 2026-12-07 18:50, BEFORE running them)

These analyses were designed **after** the one-shot test evaluation of protocol v1.0 (test results
were already known, 13:00–13:08). They are labelled post hoc everywhere. None of them changes the
pre-specified v1.0 results, which are kept unchanged in `analysis/` and `results/raw/`.
New outputs go to new files only (`results/posthoc/`, `analysis/posthoc/`, `results/raw/test_ctrlg1_*`).

## P1. Common-validation checkpoint selection (reviewer item 4)
Problem: in v1.0 each run's best checkpoint was selected on its own regime's validation set
(Normal: normal val, n=100; Mixed: mixed val, n=102), so Normal-vs-Mixed differs in both training
distribution and selection distribution.
Available material: only two checkpoints per run were saved (`best.zip` = best on own-regime
validation over evaluations every 10k steps; `final.zip`). Intermediate checkpoints were NOT saved,
so a full re-selection over the training trajectory is impossible.
Feasible analysis: for every main run, evaluate both saved checkpoints on the **common validation set**
= normal val (ns=2, scen 0, n=100) ∪ mixed val (ns=2, scen 1, n=102). Both sets are disjoint from test
(namespace ns=2). Selection score (same form as the v1.0 HP-selection score, fixed now, not tuned):
`score = 0.5 * (mw_normal / SPT_normal + mw_mixed / SPT_mixed)`; the checkpoint with the lower score is
used; ties -> best.zip. Rationale: equal weight to the two validation distributions, ratio to SPT
makes the two sets commensurable; identical rule for both regimes.
Test results for the selected checkpoints are read from the existing raw files (no new test runs).
Reported: learned vs SPT and Mixed vs Normal with the same two-level paired bootstrap (B=10000).
Limitation stated in the paper: the candidate set (2 checkpoints) still depends on own-regime
validation through `best.zip`.

## P2. Undiscounted control, gamma = 1.0 (reviewer item 5)
Question: does the main RQ1 conclusion (learned selectors do not beat SPT) depend on gamma=0.9?
Design: DQN and PPO, Normal regime only, seeds 0–4, 300k decision steps, all other hyperparameters
exactly as in `configs/selected_hp.json` (not re-tuned for gamma=1), same checkpoint rule as v1.0
(own-regime validation every 10k steps). Tag `ctrlg1`. 10 runs.
Evaluation: validation (as recorded during training) and the same test streams (ns=3) — the latter is a
second use of the test streams, for a control that selects nothing and changes no v1.0 result.
Reported as a post-hoc control, with best and final checkpoints. Mixed regime with gamma=1 is NOT run
(cost), so the gamma confound in RQ3 is not examined.
Expected cost: 10 runs x ~8–10 min, run in parallel.

## P3. Reward/return identity test (reviewer item 3)
Add a unit test with the training scale C=5, both training regimes and all fixed rules, checking
`G_undiscounted = -(W_total - W_pre)/C`, where `W_pre` is the waiting accumulated before the first
agent decision (action-independent), and that `W_pre > 0` occurs.

## P4. Audit (reviewer item 1)
`scripts/audit_reproduce.py`: independent re-computation of Tables 2–3 from `results/raw`, record checks.
