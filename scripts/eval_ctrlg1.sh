#!/usr/bin/env bash
# Post-hoc P2: test evaluation of the gamma=1 control runs (best + final), 10 in parallel.
cd "$(dirname "$0")/.."
P=env/venv/Scripts/python.exe
for d in results/runs/ctrlg1_*; do for c in best final; do echo "$d $c"; done; done |
  xargs -P 10 -n 2 sh -c "$P scripts/eval_test.py --run \$0 --ckpt \$1 >> logs/eval_ctrlg1.log 2>&1"
echo EVAL_DONE
