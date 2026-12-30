#!/bin/bash
# The whole main experiment, in order: bash run_main.sh
# Stop it and start it again as you like: finished conversations are kept. Everything is also written to logs/main.log.
# It takes the chip lock itself, once per model step, so do NOT start it through _env/gpu.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs
exec > >(tee -a logs/main.log) 2>&1
trap 'echo "stopped by hand"; exit 130' INT TERM
trap 's=$?; [ $s -eq 0 ] || echo "run_main.sh STOPPED at $(date), exit $s"' EXIT
export HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1
PY=../_env/.venv/bin/python; GPU=../_env/gpu

echo "run_main.sh started $(date)"
[ -f FREEZE.json ] || "$PY" run.py freeze                     # from here on, a changed file stops every later step
caffeinate -i "$GPU" "$PY" run.py smoke                       # gate 1, port check: stops here if the raw text differs from the saved run
caffeinate -i "$GPU" "$PY" run.py pilot                       # gate 4, pilot rule: stops here if the rule says stop
for b in A B C D; do                                          # C and D start only if they fit the time budget
  caffeinate -i "$GPU" "$PY" run.py main --block "$b"
done
"$PY" analyze.py
echo "run_main.sh finished $(date)"
