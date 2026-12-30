#!/bin/bash
# The whole main experiment, in order: bash run_main.sh
# Stop it and start it again as you like: finished patches, finished grades and passed gates are kept.
# It takes the chip lock itself, once per model step, so do NOT start it through _env/gpu.
# Everything is also written to logs/main.log. A failed gate stops it with exit 4.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p logs raw
exec > >(tee -a logs/main.log) 2>&1
trap 'echo "stopped by hand"; exit 130' INT TERM
trap 's=$?; [ $s -eq 0 ] || echo "run_main.sh STOPPED at $(date), exit $s"' EXIT
export PYTHONUNBUFFERED=1
PY=../_env/.venv/bin/python; GPU=../_env/gpu

model_step() {            # one model step under the chip lock; a crash is tried again, three times in all
  local try s
  for try in 1 2 3; do
    s=0; HF_HUB_OFFLINE=1 "$GPU" "$PY" harness/generate.py "$@" || s=$?
    [ $s -eq 0 ] && return 0
    [ $s -eq 4 ] && { echo "GATE 0 FAILED: $*"; return 4; }
    [ $s -ge 128 ] && [ $s -le 143 ] && return $s
    echo "step '$*' ended with exit $s, try $try of 3"; sleep "${PAUSE:-30}"
  done
  return $s
}

echo "run_main.sh started $(date)"
"$PY" harness/freeze.py check                                     # a locked file changed: stop
"$PY" harness/controls.py --if-needed || { echo "GATE 1 FAILED"; exit 4; }
for m in qwen2.5-7b qwen2.5-coder-7b qwen3-8b llama3.1-8b; do      # the two models that came first go first
  "$PY" harness/generate.py --is-done --models "$m" && { echo "$m: all 135 patches are there"; continue; }
  "$PY" harness/download.py --check "$m" || "$PY" harness/download.py   # no chip lock while waiting for a download
  model_step --smoke --models "$m"                                # gate 0: three trial patches with other seeds
  model_step --models "$m"                                        # 135 patches
done
"$PY" harness/grade.py                                            # CPU only; refuses fewer than 540 patches; repeats 54
"$PY" harness/reading_sheet.py                                    # diffs for reading by hand
"$PY" harness/analyze.py                                          # results/results.json, results/tables.md; reports gate 4
echo "run_main.sh finished $(date)"
