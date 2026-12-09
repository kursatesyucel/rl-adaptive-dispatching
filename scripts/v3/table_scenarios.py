"""Generate Table 1 (test scenarios) from analysis/table_workload_stats.csv (v1 test set, SPT runs) instead of typing
values into main.tex. Definitions and labels are the protocol's (configs/scenarios.yaml). Output: analysis/v3/table_scenarios.tex"""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
DEF = {"A": ("normal, new seeds", "ID/ID"), "L-lo": (r"$\rho=0.65$", "OOD/OOD"), "L-hi": (r"$\rho=0.95$", "OOD/OOD"),
       "B-in": (r"burst $m\sim U[1.5,2.5]$, $D\sim U[15,30]$", "OOD/ID"), "B-out": (r"burst $m=3.5$, $D=60$", "OOD/OOD"),
       "C-in": (r"CV $\sim U[0.5,2]$", "OOD/ID"), "C-tail": (r"CV $=3$", "OOD/OOD"),
       "C-bimodal": ("bimodal, mean 1", "OOD/OOD"), "D-in": ("B-in + C-in jointly", "OOD/OOD (new combination)"),
       "D-out": ("B-out + C-tail", "OOD/OOD")}
d = pd.read_csv(ROOT / "analysis" / "table_workload_stats.csv").set_index("scenario")
lines = [r"\begin{tabular}{lllrr}\toprule", r"Scenario & Definition & Label & jobs & decisions\\\midrule"]
for sc, (df, lab) in DEF.items():
    lines.append(f"{sc} & {df} & {lab} & {d.loc[sc, 'n_jobs']:.1f} & {d.loc[sc, 'n_decisions']:.1f}\\\\")
lines[-1] += r"\bottomrule"
lines.append(r"\end{tabular}")
out = ROOT / "analysis" / "v3" / "table_scenarios.tex"
out.write_text("\n".join(lines) + "\n")
print(out.read_text())
