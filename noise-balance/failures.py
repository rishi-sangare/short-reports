"""Counts crashes per run, so that one bad run cannot block the study. CPU only.

run.py calls start() and finish() around every run. If a training step ends with an error, run_main.sh
calls "failures.py note", which adds one failure to the run that was open. A stop by hand is not counted.
  failures.py note CODE   count the open run as crashed; exit 1 if no run was open (then it is a general fault)
  failures.py check       exit 1 if two or more blocks were given up (then the cause is probably general)"""
import json, sys

from common import MAX_FAILS, ROOT, conds_of, now, read_json, read_jsonl, write_json

DIR = ROOT / "failures"


def log(d=None): p = (d or DIR) / "log.jsonl"; return read_jsonl(p) if p.exists() else []
def start(name, d=None): write_json((d or DIR) / "open.json", {"run": name, "start": now()})
def finish(d=None): ((d or DIR) / "open.json").unlink(missing_ok=True)


def gave_up(b, d=None):
    """Runs of block b that crashed MAX_FAILS times."""
    names = [r["run"] for r in log(d)]
    return [c for c in conds_of(b) if names.count(f"b{b:02d}_{c}") >= MAX_FAILS]


def note(code, d=None):
    p = (d or DIR) / "open.json"
    if not p.exists(): return False
    r = {**read_json(p), "crashed": now(), "exit": code}
    with open((d or DIR) / "log.jsonl", "a") as f: f.write(json.dumps(r) + "\n")
    p.unlink(); print(f"run {r['run']} crashed, failure {[x['run'] for x in log(d)].count(r['run'])} of {MAX_FAILS}", flush=True)
    return True


if __name__ == "__main__":
    if sys.argv[1] == "note": sys.exit(0 if note(int(sys.argv[2])) else "no run was open: this is a general fault, not a run that crashed")
    from common import N_BLOCKS
    bad = [b for b in range(N_BLOCKS) if gave_up(b)]
    if bad: print("blocks given up:", bad, flush=True)
    sys.exit(len(bad) >= 2)
