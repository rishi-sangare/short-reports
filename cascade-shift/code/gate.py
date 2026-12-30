"""Stops run_main.sh when a gate of PROTOCOL.md section 7 fails. No model. Exit code 3 means a gate failed.

    python code/gate.py early     # after the "all" model: G2 repeatable, G3 for that model
    python code/gate.py final     # before the analysis: G1 complete, G5 search stable

A failed G2 or G3 has a fixed consequence in the protocol, so the lead may let the run go on: write the gate's name
and a reason on one line of gates/accepted.txt. G1 and G5 cannot be accepted, only repaired.
"""
import json
import os
import sys

from analyze import MIN_ACC, repeat_gate
from common import DATA, FOLDS, RAW, ROOT, read_jsonl, write_json


def rows_ok(path, want):
    return os.path.exists(path) and [r["rid"] for r in read_jsonl(path)] == want


def early():
    s = {r["query"]: r for r in read_jsonl(os.path.join(RAW, "search.jsonl"))}
    ans = read_jsonl(os.path.join(RAW, "small", "all", "test.jsonl"))
    acc = sum(s[r["pred"]]["status"] == "ok" and s[r["pred"]]["files_key"] == s[r["gold"]]["files_key"] for r in ans) / len(ans)
    return {"G2": repeat_gate(RAW), "G3": {"model": "all", "same_files_accuracy": round(acc, 4), "pass": acc >= MIN_ACC}}


def final():
    rid = {p: [r["rid"] for r in read_jsonl(os.path.join(DATA, p + ".jsonl"))] for p in ("test", "valid")}
    want = json.load(open(os.path.join(DATA, "big_requests.json")))
    bad = [f"small/{f}/{p}" for f in FOLDS for p in rid if not rows_ok(os.path.join(RAW, "small", f, p + ".jsonl"), rid[p])]
    bad += [f"small/{f}/train.json" for f in FOLDS if not os.path.exists(os.path.join(RAW, "small", f, "train.json"))]
    bad += [f"big/{f}" for f in FOLDS[1:] if not rows_ok(os.path.join(RAW, "big", f, "test.jsonl"), want[f])]
    s = read_jsonl(os.path.join(RAW, "search.jsonl"))
    un, inc = sum(not r["stable"] for r in s), sum(r["incomplete"] for r in s)
    return {"G1": {"missing": bad, "pass": not bad},
            "G5": {"queries": len(s), "unstable": un, "incomplete": inc, "pass": un == 0 and inc == 0}}


if __name__ == "__main__":
    stage = sys.argv[1]
    res = {"early": early, "final": final}[stage]()
    write_json(os.path.join(ROOT, "gates", stage + ".json"), res)
    p = os.path.join(ROOT, "gates", "accepted.txt")
    accepted = {l.split()[0] for l in open(p) if l.strip()} & {"G2", "G3"} if os.path.exists(p) else set()
    stop = False
    for g, r in res.items():
        how = "pass" if r["pass"] else "FAILED, accepted by the lead" if g in accepted else "FAILED"
        stop |= how == "FAILED"
        print(f"gate {g}: {how}  {({k: v for k, v in r.items() if k != 'pass'})}", flush=True)
    sys.exit(3 if stop else 0)
