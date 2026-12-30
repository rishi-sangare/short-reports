#!/bin/bash
# The whole main experiment, in order. Stop and start it as you like: finished parts are skipped.
# It takes the chip lock itself for each model step, so do NOT start it through _env/gpu.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs failures gates
exec > >(tee -a logs/main.log) 2>&1
trap 'echo "stopped by hand"; exit 130' INT TERM
trap 's=$?; [ $s -eq 0 ] || echo "run_main.sh STOPPED at $(date), exit $s"' EXIT
PY=../_env/.venv/bin/python; GPU=../_env/gpu; LAST=14
echo "run_main.sh started $(date)"
rm -f failures/open.json                                    # left by a stop by hand, not a crash
[ -f gates/main_started ] || { "$GPU" "$PY" run.py gates; date > gates/main_started; }          # G1, G2
for b in $(seq 0 $LAST); do "$GPU" "$PY" run.py judge --blocks "$b"; done
"$GPU" "$PY" run.py judge-test
[ -f gates/g4.json ] && grep -q '"pass": true' gates/g4.json || "$PY" build_sets.py             # G3, G4
for b in $(seq 0 $LAST); do
  s=0; "$GPU" "$PY" run.py train --blocks "$b" || s=$?
  while [ $s -ne 0 ]; do                                    # a crash is counted; after three the block is given up
    "$PY" failures.py note $s; sleep "${NB_PAUSE:-30}"
    s=0; "$GPU" "$PY" run.py train --blocks "$b" || s=$?
  done
  "$PY" failures.py check                                   # stops if two blocks were given up
done
"$PY" analyze.py
echo "run_main.sh finished $(date)"
