#!/bin/bash
# The whole main run, in order. Safe to start again after a stop: finished issues and shards are kept.
#   bash run_main.sh
# Exit codes: 0 done, 4 a gate failed (see PROTOCOL.md section 8), anything else is an error. Everything is written to logs/main.log.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs
PY=.venv/bin/python; GPU=../_env/gpu; LOG=logs/main.log
step() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; set +e; "$@" 2>&1 | tee -a "$LOG"; local r=${PIPESTATUS[0]}; set -e
         if [ "$r" -ne 0 ]; then echo "[$(date '+%F %T')] STOPPED, exit $r: $*" | tee -a "$LOG"; exit "$r"; fi; }
step $PY src/freeze.py                       # writes FREEZE.json the first time, checks it every other time
for s in loc verified gots; do step $PY src/rank_bm25.py $s; done
step $PY src/analyze.py --gates              # pass or fail only, no score; stops here with exit 4 before any GPU time is spent
for s in verified gots; do
  if ! $PY src/embed.py $s --is-done >> "$LOG" 2>&1; then step $GPU $PY src/embed.py $s; fi
  step $PY src/rank_dense.py $s
done
step $PY src/analyze.py
echo "[$(date '+%F %T')] MAIN RUN DONE" | tee -a "$LOG"
