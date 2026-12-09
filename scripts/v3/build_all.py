"""Revision v3 build: raw results -> analyses -> tables/figures -> checksums -> PDF.

Does NOT re-run simulations or training (those are in partb.py, eval_v3.py, privileged_v3.py,
deviation_v3.py and check/verify scripts; see revision_v3/REPRODUCIBILITY_REPORT.md).

usage: python scripts/v3/build_all.py [--no-pdf]
"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
TECTONIC = Path(r"C:\Users\eyuce\anaconda3\Library\bin\tectonic.exe")
STEPS = [
    ["scripts/v3/parta.py"],
    ["scripts/v3/privileged_analysis.py"],
    ["scripts/v3/deviation_analysis.py"],
    ["scripts/v3/analyze_v3.py"],
    ["scripts/v3/table_scenarios.py"],
    ["scripts/v3/tables_v3.py"],
    ["scripts/v3/figures_v3.py"],
]
HASHED = ["results_v3/raw", "results_v3/partb", "configs/v3", "analysis/v3", "figures/v3"]


def run(cmd, cwd=ROOT):
    print(">>", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def checksums():
    lines = []
    for d in HASHED:
        for f in sorted((ROOT / d).rglob("*")):
            if f.is_file():
                lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(ROOT).as_posix()}")
    (ROOT / "revision_v3" / "CHECKSUMS.sha256").write_text("\n".join(lines) + "\n")
    print(f"checksums: {len(lines)} files")


def main():
    for s in STEPS:
        run([PY, *s])
    checksums()
    if "--no-pdf" not in sys.argv:
        run([str(TECTONIC), "main.tex"], cwd=ROOT / "paper")


if __name__ == "__main__":
    main()
