"""Runs the real run_main.sh from start to end in a temporary copy, with 5 training steps and a few VALIDATION
requests in place of the test split. Uses the GPU for under 3 minutes and takes the chip lock through run_main.sh.
It never reads data/test.jsonl and writes nothing in this folder.

    python tests/smoke_main.py        # do NOT start it through the gpu lock

Two small models ("all", "hide_or_terms") and one big-model prompt are real. The other nine are filled in beforehand
with made-up answers, so this also checks that finished parts are skipped. Five steps cannot train a model, so gate
G3 must stop the script; the smoke test then accepts G3 and starts it again.
"""
import json, os, shutil, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
from common import DATA, FOLDS, KINDS, read_jsonl, sha256, write_json, write_jsonl

T0 = time.time()
with tempfile.TemporaryDirectory() as top:
    p = os.path.join(top, "paper")
    shutil.copytree(os.path.join(ROOT, "code"), p + "/code", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(ROOT, "run_main.sh"), p)
    os.symlink(os.path.join(os.path.dirname(ROOT), "_env"), top + "/_env")
    os.symlink(os.path.join(ROOT, "index"), p + "/index")
    s = open(p + "/code/common.py").read()
    assert s.count("TRAIN_SEED, ITERS = 6, 500") == 1
    open(p + "/code/common.py", "w").write(s.replace("TRAIN_SEED, ITERS = 6, 500", "TRAIN_SEED, ITERS = 6, 5"))

    # small data folder, in the same format
    rows = read_jsonl(os.path.join(DATA, "valid.jsonl"))
    ids = {k: sorted({r["id"] for r in rows if r["kind"] == k}) for k in KINDS}
    test = [r for r in rows if r["id"] in ids[r["kind"]][:5]]
    valid = [r for r in rows if r["id"] in ids[r["kind"]][5:7]]
    d = p + "/data"
    write_jsonl(d + "/test.jsonl", test)
    write_jsonl(d + "/valid.jsonl", valid)
    use = {r["id"] for r in test + valid}
    write_jsonl(d + "/items.jsonl", [e for e in read_jsonl(os.path.join(DATA, "items.jsonl")) if e["id"] in use])
    for f in ("shots.json", "kinds.json"):
        shutil.copy(os.path.join(DATA, f), d)
    big = {"hide_" + k: [r["rid"] for r in test if r["kind"] == k or r["id"] == ids[r["kind"]][0]] for k in KINDS}
    write_json(d + "/big_requests.json", big)
    for f in ("all", "hide_or_terms"):
        os.makedirs(f"{d}/train/{f}")
        shutil.copy(os.path.join(DATA, "train", f, "train.jsonl"), f"{d}/train/{f}")
        write_jsonl(f"{d}/train/{f}/valid.jsonl", read_jsonl(os.path.join(DATA, "train", f, "valid.jsonl"))[:16])
    files = ["items.jsonl", "test.jsonl", "valid.jsonl", "shots.json", "kinds.json", "big_requests.json"]
    write_json(d + "/manifest.json", {"sha256": {f: sha256(os.path.join(d, f)) for f in files}})

    def fake(rows, seed):
        return [{**{k: r[k] for k in ("rid", "id", "kind", "gold")}, "pred": r["gold"], "tokens": [1],
                 "logprobs": [-((i * 7919 + seed) % 997) / 997], "stop": "eos", "stop_logprob": -0.01} for i, r in enumerate(rows)]
    by = {r["rid"]: r for r in test}
    for n, f in enumerate(FOLDS):
        if f in ("all", "hide_or_terms"):
            continue
        write_json(f"{p}/raw/small/{f}/train.json", {"made_up": True})
        write_jsonl(f"{p}/raw/small/{f}/test.jsonl", fake(test, n))
        write_jsonl(f"{p}/raw/small/{f}/valid.jsonl", fake(valid, n))
        write_jsonl(f"{p}/raw/big/{f}/test.jsonl", fake([by[i] for i in big[f]], n))

    def main():
        r = subprocess.run(["bash", p + "/run_main.sh"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(r.stdout, f"--- exit {r.returncode}, {time.time() - T0:.0f}s since start", flush=True)
        return r
    r = main()
    assert r.returncode == 3 and "gate G2: pass" in r.stdout and "gate G3: FAILED" in r.stdout
    assert not os.path.exists(p + "/raw/small/hide_or_terms/test.jsonl") and not os.path.exists(p + "/results")
    open(p + "/gates/accepted.txt", "w").write("G3 smoke test, 5 training steps\n")
    r = main()
    assert r.returncode == 0 and "FAILED, accepted by the lead" in r.stdout and "run_main.sh finished" in r.stdout
    assert "train all" not in r.stdout and "gate G1: pass" in r.stdout and "gate G5: pass" in r.stdout
    res = json.load(open(p + "/results/results.json"))
    assert len(res["primary"]["per_kind"]) == 10 and res["gates"]["G2_repeatable"]["pass"]
    a = read_jsonl(p + "/raw/small/hide_or_terms/test.jsonl")[0]
    assert len(a["tokens"]) == len(a["logprobs"]) and a["stop_logprob"] is not None
    log = open(p + "/logs/main.log").read()
    print("GPU seconds:", [l for l in log.splitlines() if l.startswith("[gpu] ran")])
print("smoke test of the full path passed")
