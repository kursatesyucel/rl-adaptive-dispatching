"""revision v2 (P0, audit item A1): training objective vs. evaluation metric.

Training maximises the undiscounted return  G = -(W - W_pre)/C,  i.e. minimises E[W] (total waiting).
The primary metric is the stream-averaged mean waiting  (1/n) sum_j W_j / N_j.
Because N_j varies across streams, the two aggregate objectives weight streams differently.
This script reports, for every learned configuration and scenario, the excess over SPT under
  (i)   episode-averaged mean waiting      mean_j (W_j / N_j)          (paper's primary metric)
  (ii)  job-weighted mean waiting          sum_j W_j / sum_j N_j
  (iii) total waiting per stream           mean_j W_j                  (training objective)
Within a scenario all methods see the same streams, so N_j is identical across methods and
(ii) and (iii) give the same relative difference to SPT; both are reported for completeness.
Output: analysis/v2/table_objective_metrics.csv and .tex
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ORDER = ["A", "L-lo", "L-hi", "B-in", "B-out", "C-in", "C-tail", "C-bimodal", "D-in", "D-out"]
LEARNED = ["DQN-Normal", "DQN-Mixed", "PPO-Normal", "PPO-Mixed"]


def main():
    raw = ROOT / "results" / "raw"
    fs = [f for f in raw.glob("test_*.csv")
          if not f.stem.startswith("test_ctrlg1") and not f.stem.endswith("_final")
          and not f.stem.startswith("test_RandomRule_s1") and not f.stem.startswith("test_RandomRule_s2")]
    df = pd.concat([pd.read_csv(f) for f in fs])
    df = df[df.family == "main"]
    g = df.groupby(["scenario", "method"]).agg(ep_mean=("mean_wait", "mean"), W=("total_wait", "sum"),
                                                N=("n_jobs", "sum"), W_mean=("total_wait", "mean"))
    g["job_weighted"] = g.W / g.N
    rows = []
    for sc in ORDER:
        s = g.loc[sc]
        spt = s.loc["SPT"]
        for m in LEARNED:
            rows.append(dict(scenario=sc, method=m,
                             rel_episode_mean=100 * (s.loc[m, "ep_mean"] / spt.ep_mean - 1),
                             rel_job_weighted=100 * (s.loc[m, "job_weighted"] / spt.job_weighted - 1),
                             rel_total=100 * (s.loc[m, "W_mean"] / spt.W_mean - 1)))
    T = pd.DataFrame(rows)
    cv = df[df.method == "SPT"].groupby("scenario").n_jobs.agg(lambda x: x.std() / x.mean())
    out = ROOT / "analysis" / "v2"
    out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "table_objective_metrics.csv", index=False)
    summary = dict(max_abs_gap_pp=float((T.rel_episode_mean - T.rel_job_weighted).abs().max()),
                   sign_changes=int((np.sign(T.rel_episode_mean) != np.sign(T.rel_job_weighted)).sum()),
                   n_cells=len(T), cv_n_jobs_min=float(cv.min()), cv_n_jobs_max=float(cv.max()))
    pd.Series(summary).to_json(out / "objective_metrics_summary.json", indent=1)
    lines = ["\\begin{tabular}{l" + "rr" * 4 + "}", "\\toprule",
             " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{m}}}" for m in LEARNED) + " \\\\",
             "Scenario & " + " & ".join(["ep.\\ mean & job-wt."] * 4) + " \\\\", "\\midrule"]
    for sc in ORDER:
        t = T[T.scenario == sc].set_index("method")
        lines.append(sc + " & " + " & ".join(f"{t.loc[m, 'rel_episode_mean']:.3f} & {t.loc[m, 'rel_job_weighted']:.3f}"
                                             for m in LEARNED) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    (out / "table_objective_metrics.tex").write_text("\n".join(lines))
    print(summary)


if __name__ == "__main__":
    main()
