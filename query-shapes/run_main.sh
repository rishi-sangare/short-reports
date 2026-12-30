#!/bin/bash
# The whole main experiment, in order: bash run_main.sh
# Stop it and start it again as you like: finished steps are skipped. Everything is also written to logs/main.log.
# Every model step takes the shared chip lock by itself through ../_env/gpu (run.py does this, one step at a time),
# so do NOT start this script through _env/gpu.
#   bash run_main.sh data       write the requests, freeze the data, print a sample, then stop (to read it before training)
#   bash run_main.sh fallback   only once, only after gate 1 failed: 350 steps, no dose 160, then everything again
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs raw
exec > >(tee -a logs/main.log) 2>&1
trap 'echo "stopped by hand"; exit 130' INT TERM
trap 's=$?; [ $s -eq 0 ] || echo "run_main.sh STOPPED at $(date), exit $s"' EXIT
export HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1
PY=../_env/.venv/bin/python

echo "run_main.sh ${1:-} started $(date)"
[ "${1:-}" = fallback ] && "$PY" run.py fallback
"$PY" run.py describe                            # model step: requests. Then the data are frozen and checked.
"$PY" build.py show > logs/data_sample.txt       # 4 rows of every cell, for reading by eye
[ "${1:-}" = data ] && { cat logs/data_sample.txt; echo "data are ready, no training started"; exit 0; }
"$PY" run.py gate                                # model step: first zero-repair run. Stops here if gate 1 fails or no operator is new.
"$PY" run.py main                                # model steps: 27 more runs, 2 baselines
"$PY" run.py files                               # full file sets from the search tool, no model
"$PY" analyze.py                                 # results.json, tables.md, hand_check.jsonl
echo "run_main.sh finished $(date)"
