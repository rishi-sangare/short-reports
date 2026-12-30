#!/bin/bash
# The whole main experiment, in order. Stop it with Ctrl-C and start it again as you like: finished parts are skipped.
# It takes the chip lock itself, once per model step, so do NOT start it through _env/gpu.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs gates raw
exec > >(tee -a logs/main.log) 2>&1
trap 'echo "stopped by hand"; exit 130' INT TERM
trap 's=$?; [ $s -eq 0 ] || echo "run_main.sh STOPPED at $(date), exit $s"' EXIT
export HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1
PY=../_env/.venv/bin/python; GPU=../_env/gpu
KINDS="sym_in_repo sym_any_repo error_string file_named error_not_tests term_in_dir case_exact_no_tests sym_in_dir go_method_on_type or_terms"

model_step() {            # runs one model step under the chip lock; a crash is tried again, three times in all
  local try s
  for try in 1 2 3; do
    s=0; "$GPU" "$PY" code/run.py "$@" || s=$?
    [ $s -eq 0 ] && return 0
    [ $s -ge 128 ] && [ $s -le 143 ] && return $s
    echo "step '$*' crashed (exit $s), try $try of 3"; sleep "${PAUSE:-30}"
  done
  return $s
}
small_done() { [ -f "raw/small/$1/train.json" ] && [ -f "raw/small/$1/valid.jsonl" ] && [ -f "raw/small/$1/test.jsonl" ]; }

echo "run_main.sh started $(date)"
small_done all || model_step small --fold all
[ -f raw/repeat/all.jsonl ] || model_step repeat
if [ ! -f gates/early_ok ]; then
  "$PY" code/run.py score                                   # search only, no model
  "$PY" code/gate.py early                                  # G2, and G3 for the "all" model
  date > gates/early_ok
fi
for k in $KINDS; do small_done "hide_$k" || model_step small --fold "hide_$k"; done
for k in $KINDS; do [ -f "raw/big/hide_$k/test.jsonl" ] || { model_step big; break; }; done
"$PY" code/run.py score
"$PY" code/gate.py final                                    # G1, G5
"$PY" code/analyze.py                                       # also prints G3 and G4 for every model
echo "run_main.sh finished $(date)"
