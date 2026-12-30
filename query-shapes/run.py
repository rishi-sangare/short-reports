"""Runs the whole experiment in order. Resumable: finished steps are skipped.

  python run.py describe   requests written by the local 7B model, then the data are frozen
  python run.py gate       first zero-repair run; must reach 0.80 on the old shapes, and the operators must be new to it
  python run.py main       the other 27 training runs and the 2 untuned baselines
  python run.py files      full result sets from the search tool (CPU)
  python run.py all        all of the above in order, stops if a gate fails
  python run.py fallback   ONLY if the gate failed: 350 steps, no dose 160, then 'all' again
                           (run_main.sh calls these for you)

This script loads no model itself. Each model job is started through ../_env/gpu,
one at a time, so the other papers can use the chip in between.
"""
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from build import HERE, load, zoekt
from analyze import gate2, pred_text, score_rows, without_op

PY, GPU = sys.executable, os.path.join(os.path.dirname(HERE), "_env", "gpu")
CFG = HERE + "/raw/config.json"
GATE = 0.80


def cfg():
    return json.load(open(CFG)) if os.path.exists(CFG) else {"steps": 250, "drop160": False, "fallback": False}


def sh(*args, gpu=False):
    """One step. A model step that crashes is tried again with the same seed, three times in all, and noted in raw/retries.log."""
    cmd = ([GPU] if gpu else []) + [PY, *args]
    for n in range(1, 4 if gpu else 2):
        print(time.strftime("%H:%M:%S"), "$", " ".join(os.path.basename(c) if "/" in c else c for c in cmd), flush=True)
        r = subprocess.run(cmd, cwd=HERE).returncode
        if not r:
            return
        if gpu:
            open(HERE + "/raw/retries.log", "a").write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} try {n} exit {r}: {' '.join(args)}\n")
            time.sleep(float(os.environ.get("PAUSE", "20")))
    sys.exit(f"step failed with exit code {r}: {args}. Fix the cause, then run the same command again.")


def frozen():
    """Stop if any frozen file changed after the data were frozen."""
    p = HERE + "/data/MANIFEST.json"
    if not os.path.exists(p):
        sys.exit("data are not frozen yet: python run.py describe")
    for f, h in json.load(open(p))["sha256"].items():
        assert hashlib.sha256(open(f"{HERE}/{f}", "rb").read()).hexdigest() == h, f"{f} changed after the freeze"


def done(name):
    n = len(load(f"{HERE}/raw/preds/{name}.jsonl"))
    return n > 0 and n == len(load(HERE + "/data/test.jsonl")) and os.path.exists(f"{HERE}/raw/meta/{name}.json")


def describe():
    if os.path.exists(HERE + "/data/MANIFEST.json"):
        return frozen()
    sh("describe.py", gpu=True)
    sh("build.py", "freeze")


def gate():
    frozen()
    name = "zero-d0-s0"
    if not done(name):
        sh("run_one.py", "train", name, "--steps", str(cfg()["steps"]), gpu=True)
    rows = score_rows(load(HERE + "/data/test.jsonl"), {p["rid"]: p["raw"] for p in load(f"{HERE}/raw/preds/{name}.jsonl")})
    ok = [r["ok"] for r in rows if r["op"] is None]
    acc, g2 = sum(ok) / len(ok), gate2([rows])
    known = [op for op in g2 if not g2[op]["passed"]]
    json.dump({"old_shape_exact": acc, "n": len(ok), "pass_mark": GATE, "passed": acc >= GATE, "gate2_seed0": g2, **cfg()}, open(HERE + "/raw/gate.json", "w"), indent=1)
    print(f"GATE 1: old shapes {sum(ok)}/{len(ok)} = {acc:.3f}, pass mark {GATE}: {'PASS' if acc >= GATE else 'FAIL'}", flush=True)
    for op, v in g2.items():
        print(f"GATE 2, seed 0: {op}: operator clause right without any repair {v['operator_clause_right']:.3f}, whole query right {v['exact']:.3f}: "
              + ("new to the model" if v["passed"] else f"ALREADY KNOWN (above {v['pass_mark']})"), flush=True)
    if acc < GATE:
        sys.exit("Gate 1 failed. " + ("This was the fallback setting: drop the paper." if cfg()["fallback"] else "Next, once only: bash run_main.sh fallback"))
    if len(known) == len(g2):
        sys.exit("Gate 2 failed for all three operators in the first run: nothing here is new to the model. Drop the paper.")


def main_runs():
    from schedule import runs
    gate()
    todo = [r for r in runs() if not (cfg()["drop160"] and r["dose"] == 160)]
    for i, r in enumerate(todo):
        if not done(r["name"]):
            print(f"--- run {i+1} of {len(todo)}: {r['name']}", flush=True)
            sh("run_one.py", "train", r["name"], "--steps", str(cfg()["steps"]), gpu=True)
    for m in ("1.5b", "7b"):
        if not done(f"base-{m}-8shot"):
            sh("run_one.py", "base", m, gpu=True)


def files():
    """raw/filesets.json: query -> [accepted by Zoekt, number of files, hash of the full file list]."""
    p = HERE + "/raw/filesets.json"
    have = json.load(open(p)) if os.path.exists(p) else {}
    qs = {r["query"] for r in load(HERE + "/data/test.jsonl")}
    for f in sorted(os.listdir(HERE + "/raw/preds")):
        if f.endswith(".jsonl") and not f.startswith("smoke"):
            qs |= {pred_text(r["raw"]) for r in load(f"{HERE}/raw/preds/{f}")}
    # the gold query without its operator clause, to see what same-results scoring can miss
    qs |= {without_op(r["query"], r["op"]) for r in load(HERE + "/data/test.jsonl") if r["op"]}
    need = sorted(q for q in qs if q not in have and q)
    with ThreadPoolExecutor(8) as ex:
        for q, (ok, fs) in zip(need, ex.map(zoekt, need)):
            have[q] = [ok, len(fs), hashlib.sha1("\n".join(fs).encode()).hexdigest()]
    json.dump(have, open(p, "w"))
    print(f"file sets for {len(have)} queries ({len(need)} new)")


def fallback():
    g = json.load(open(HERE + "/raw/gate.json"))
    assert not g["passed"] and not g["fallback"], "fallback is only allowed once, after a failed gate"
    os.makedirs(HERE + "/raw/failed_gate", exist_ok=True)
    for f in ("preds/zero-d0-s0.jsonl", "meta/zero-d0-s0.json", "gate.json"):
        os.replace(f"{HERE}/raw/{f}", f"{HERE}/raw/failed_gate/{os.path.basename(f)}")
    json.dump({"steps": 350, "drop160": True, "fallback": True}, open(CFG, "w"))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    steps = {"describe": [describe], "gate": [gate], "main": [main_runs], "files": [files], "fallback": [fallback],
             "all": [describe, gate, main_runs, files]}
    if what not in steps:
        sys.exit(__doc__)
    for s in steps[what]:
        s()
