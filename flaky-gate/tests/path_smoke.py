"""Runs the real run_main.sh from start to end in a temporary copy, with real models and a few DEVELOPMENT conversations
in place of the pilot and main sets. About 2 minutes of GPU time. run_main.sh takes the chip lock itself.
    python tests/path_smoke.py        do NOT start it through _env/gpu
No pilot or main conversation reaches a model. Scores of edited prompts are neither printed nor kept: the copy is deleted at the end."""
import json, os, pathlib, shutil, subprocess, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent.parent
load = lambda f: json.loads((HERE / f).read_text())
SMALL = '''
PICK, PICK_BAD = PICK[:2], PICK_BAD[:1]
BLOCKS = {"A": ("7b", 0.7, {"base": 2, **{v: 2 for v in PICK}, **{v: 1 for v in PICK_BAD}}), "B": ("7b", 0.0, {"base": 2, **{v: 1 for v in PICK + PICK_BAD}}),
          "C": ("3b", 0.0, {"base": 2, **{v: 1 for v in PICK}}), "D": ("7b", 0.0, {REST[0]: 1})}
'''
with tempfile.TemporaryDirectory() as top:
    p = pathlib.Path(top) / "paper"; p.mkdir(); os.symlink(HERE.parent / "_env", pathlib.Path(top) / "_env")
    for f in HERE.iterdir():
        if f.is_file() and f.suffix in (".py", ".md", ".sh"): shutil.copy(f, p)
    for d in ("prompts", "data"): shutil.copytree(HERE / d, p / d)
    shutil.copytree(HERE / "agent", p / "agent", ignore=shutil.ignore_patterns("node_modules")); os.symlink(HERE / "agent/node_modules", p / "agent/node_modules")
    with open(p / "plan.py", "a") as h: h.write(SMALL)
    dev = load("data/dev.json"); old = {json.loads(l)["conv"]: json.loads(l)["result"]["pass"] for l in (HERE / "raw/dev-7b/base__r01.jsonl").read_text().splitlines()}
    good, bad = [c for c in dev if old[c["id"]]], [c for c in dev if not old[c["id"]]]
    put = lambda name, convs: (p / f"data/{name}.json").write_text(json.dumps(convs))
    put("original", load("data/original.json")[:10]); put("pilot", good[:4] + bad[:2]); put("main", good[4:7])
    def main():
        t = time.time(); r = subprocess.run(["bash", str(p / "run_main.sh")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(*[l for l in r.stdout.split("# Tables made by analyze.py")[0].splitlines() if l.startswith(("[gpu]", "run_main", "frozen", "block", "pilot", "DECISION", "Traceback", "PORT", "PILOT", "These")) or "Error" in l], sep="\n")
        print(f"--- exit {r.returncode} after {time.time() - t:.0f}s", flush=True); return r
    r = main(); assert r.returncode == 0 and "DECISION: go" in r.stdout and "run_main.sh finished" in r.stdout, r.stdout[-3000:]
    R = json.loads((p / "results.json").read_text()); assert set(R["blocks"]) == set("ABCD") and not R["partial"] and {"A", "B_and_D", "C"} <= set(R)
    assert R["B_and_D"]["repeat_check"]["exact"] and R["C"]["repeat_check"]["exact"] and sum(b["agent_errors"] for b in R["blocks"].values()) == 0
    state = json.loads((p / "BLOCKS.json").read_text()); assert set(state) == {"C", "D"}
    print("ms per call:", {k: round(b["ms_per_call"]) for k, b in R["blocks"].items()}, "| block C expected", state["C"]["minutes_expected"], "min, took", round(R["blocks"]["C"]["seconds"] / 60, 2))
    assert "results.json" in {f.name for f in p.iterdir()} and (p / "logs/main.log").exists()
    # a changed file after the freeze must stop the script before any model is loaded in the main blocks
    with open(p / "PROTOCOL.md", "a") as h: h.write("changed\n")
    ok = subprocess.run([str(HERE.parent / "_env/.venv/bin/python"), "run.py", "main", "--block", "A"], cwd=p, capture_output=True, text=True); assert ok.returncode != 0 and "changed after the freeze" in ok.stderr
print("smoke test of the full path passed")
