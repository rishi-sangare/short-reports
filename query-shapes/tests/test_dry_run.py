"""Whole pipeline without a model, in a temporary copy: template requests for the
real gold queries -> freeze -> schedule -> made-up answers -> gate -> file sets -> analysis.
Needs data/queries.jsonl and index/. Nothing in the paper folder is changed."""
import collections, json, os, random, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from build import load
from frames import FRAMES, LANG_WORD, OLD, OPS

CHILD = '''
import json, random, sys
from build import *; from schedule import *; from analyze import without_op
p = pools(); R = runs(); T = load(HERE + "/data/test.jsonl")
assert len(R) == 28 and len({r["name"] for r in R}) == 28 and len(T) == 480
tq = {t["query"] for t in T}
S = {r["name"]: stream(p, r, 250) for r in R}
for n, s in S.items():
    assert len(s) == 2000 and not tq & {x["query"] for x in s}
for d in (12, 40, 160):
    for s in range(8):
        a, b = S.get(f"spread-d{d}-s{s}"), S.get(f"one-d{d}-s{s}")
        if not a: continue
        diff = 0
        for x, y in zip(a, b):
            assert x["op"] == y["op"]                      # same slot, same operator
            if x["op"] is None: assert x["rid"] == y["rid"]  # same base row in the same place
            else: diff += x["rid"] != y["rid"]
        for op in OPS:
            assert len({x["id"] for x in a if x["op"] == op}) == len({x["id"] for x in b if x["op"] == op}) <= d
            assert {x["frame"] for x in b if x["op"] == op} == {frames_for(op, s)} and len({x["frame"] for x in a if x["op"] == op}) == 4
        print(d, s, "repair slots that differ", diff, "of", sum(x["op"] is not None for x in a))
for op in OPS:
    u = [{x["id"] for s in range(8) for x in repair_rows(p, arm, 40, s, op)} for arm in ("one", "spread")]
    assert u[0] == u[1] and len(u[0]) == 320, op
os.makedirs(HERE + "/raw/preds"); os.makedirs(HERE + "/raw/meta"); rng = random.Random(0)
for n in [r["name"] for r in R] + ["base-1.5b-8shot", "base-7b-8shot"]:
    pr = {"spread": .8, "one": .5, "zero": .02}.get(n.split("-")[0], .3)
    with open(f"{HERE}/raw/preds/{n}.jsonl", "w") as fh:
        for t in T:
            q = t["query"] if rng.random() < (pr if t["op"] else .95) else (without_op(t["query"], t["op"]) if t["op"] else "(broken")
            fh.write(json.dumps({"rid": t["rid"], "raw": q}) + "\\n")
    json.dump({"total_s": 1}, open(f"{HERE}/raw/meta/{n}.json", "w"))
'''


def request(e, style):
    f, (op, main, extra) = e["facts"], FRAMES[e["frame"]]
    a = f.get("names", [""])
    s = {"sym": f"where {a[0]} is defined", "term": f"code with {a[0]}", "err": f'"{f.get("error")}"', "fname": f"files named {f.get('file')}",
         "gometh": f"method {f.get('method')} on {f.get('receiver')}", "or": " or ".join(a), "or3": " or ".join(a), "orsym": f"where {' or '.join(a)} is defined"}[main]
    s = ("find " if style == 1 else "please search for ") + s
    s += f" in files called {f['file']}" if "infile" in extra else ""
    s += f" under {f['dir']}/" if "dir" in extra else ""
    s += f" in the {f['repo']} repository" if "repo" in extra else ""
    s += f", {LANG_WORD[f['lang']]} code only" if op == "lang" else ""
    return s + (", exclude tests" if op == "notest" else "")


def main():
    tmp = tempfile.mkdtemp()
    root = tmp + "/paper"
    os.makedirs(root + "/data"); os.makedirs(tmp + "/_env")
    for f in os.listdir(HERE):
        if f.endswith((".py", ".sh")):
            shutil.copy(f"{HERE}/{f}", root)
    os.symlink(HERE + "/index", root + "/index")
    shutil.copy(HERE + "/data/queries.jsonl", root + "/data")
    open(tmp + "/_env/gpu", "w").write("#!/bin/sh\necho 'no model may start in the dry run'; exit 9\n"); os.chmod(tmp + "/_env/gpu", 0o755)
    os.symlink(os.path.dirname(os.path.dirname(os.path.abspath(sys.executable))), tmp + "/_env/.venv")
    with open(root + "/data/requests_raw.jsonl", "w") as fh:
        for e in load(root + "/data/queries.jsonl"):
            fh.write(json.dumps({"id": e["id"], "attempt": 0, "raw": f"1. {request(e, 1)}\n2. {request(e, 2)}"}) + "\n")
    run = lambda *c: subprocess.run([sys.executable, *c], cwd=root, check=True)
    run("build.py", "freeze")
    run("-c", CHILD)
    main_sh = lambda *a: subprocess.run(["bash", root + "/run_main.sh", *a], capture_output=True, text=True, env={**os.environ, "PAUSE": "0"})
    for _ in range(2):            # every model answer is in place, so no model step may start, and a second call changes nothing
        m = main_sh()
        assert m.returncode == 0, m.stdout[-3000:] + m.stderr[-3000:]
    log = open(root + "/logs/main.log").read()
    assert log.count("GATE 1") >= 2 and "GATE 2, seed 0: or" in log and "run_main.sh finished" in log
    r = json.load(open(root + "/results.json"))
    p = r["primary"]
    assert p["verdict"] == "spread_better" and p["ci95"][0] < 0.30 < p["ci95"][1], p
    assert r["gates"]["gate1_old_shapes"]["passed"] and len(r["runs_found"]) == 28 and "base-7b-8shot" in r["per_run"]
    print("blind to a dropped operator:", r["blind_to_dropped_operator"])
    # a missing run starts a model step: here the stand-in for the chip wrapper fails, three tries are noted, the script stops
    os.remove(root + "/results.json"); os.remove(root + "/raw/preds/one-d40-s3.jsonl")
    m = main_sh()
    assert m.returncode != 0 and not os.path.exists(root + "/results.json") and len(open(root + "/raw/retries.log").readlines()) == 3
    # a failed gate 1 stops everything; the fallback is allowed once
    z = root + "/raw/preds/zero-d0-s0.jsonl"
    good = load(z)
    write = lambda rows: open(z, "w").write("".join(json.dumps(x) + "\n" for x in rows))
    write([{**x, "raw": "wrong"} for x in good])
    m = main_sh()
    assert m.returncode != 0 and "Gate 1 failed" in m.stdout and not os.path.exists(root + "/results.json"), m.stdout[-2000:]
    m = main_sh("fallback")
    assert json.load(open(root + "/raw/config.json")) == {"steps": 350, "drop160": True, "fallback": True} and not os.path.exists(z) and m.returncode != 0
    # a model that already knows all three operators stops at gate 2
    os.remove(root + "/raw/config.json")
    gold = {x["rid"]: x["query"] for x in load(root + "/data/test.jsonl")}
    write([{"rid": x["rid"], "raw": gold[x["rid"]]} for x in good]); json.dump({"total_s": 1}, open(root + "/raw/meta/zero-d0-s0.json", "w"))
    m = main_sh()
    assert m.returncode != 0 and "Gate 2 failed for all three" in m.stdout, m.stdout[-2000:]
    # a changed frozen file must stop the run
    open(root + "/canon.py", "a").write("\n# changed\n")
    m = main_sh()
    assert m.returncode != 0 and "changed after the freeze" in m.stdout
    shutil.rmtree(tmp)
    print("ok dry run")


if __name__ == "__main__":
    main()
