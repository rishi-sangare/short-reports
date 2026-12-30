"""Runs the agent on the scripted conversations and saves every raw output.
  python run.py freeze            hash the protocol, code, prompts and data into FREEZE.json
  gpu python run.py smoke         port check: the 30 original conversations at temperature 0; fails if any text differs from the saved run
  gpu python run.py pilot         the pilot and its pass rule; writes PILOT.json
  gpu python run.py main --block A   one block (A, B, C or D); C and D start only if they fit the time budget; safe to stop and start again
run_main.sh does all of this in order.
Raw output: raw/<block>/<version>__r<NN>.jsonl, one line per conversation."""
import argparse, datetime, hashlib, json, os, pathlib, sys, time

from importlib import metadata

import plan
from engine import Agent, Engine, call_seed

HERE = pathlib.Path(__file__).parent
RAW = HERE / "raw"
STATE = HERE  # where FREEZE.json, PILOT.json and BLOCKS.json live
now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
load = lambda name: json.loads((HERE / f"data/{name}.json").read_text())


conv_sha = lambda c: hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()


def done_lines(path):
    """Finished conversations in a run file. A half-written last line is dropped."""
    if not path.exists(): return {}
    good = {}
    keep = []
    for line in path.read_text().split("\n"):
        if not line: continue
        try: d = json.loads(line)
        except json.JSONDecodeError: continue
        good[d["conv"]] = d; keep.append(line)
    text = "".join(l + "\n" for l in keep)
    if text != path.read_text():
        tmp = path.with_suffix(".tmp"); tmp.write_text(text); os.replace(tmp, path)
    return good


def one_run(eng, agent, block, temperature, version, rep, convs, ground, tick=lambda *_: None):
    convs = plan.select(block, version, rep, convs)
    path = RAW / block / f"{version}__r{rep:02d}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    have = done_lines(path)
    system = (HERE / f"prompts/{version}.txt").read_text()
    assert plan.sha(f"prompts/{version}.txt") == plan.VERSIONS[version]["sha256"], version
    rows = []
    with open(path, "a") as f:
        for conv in convs:
            if conv["id"] in have:
                d = have[conv["id"]]
                assert d["prompt_sha256"] == plan.VERSIONS[version]["sha256"] and d["conv_sha256"] == conv_sha(conv) and d["ground"] == ground and d["revision"] == eng.revision, f"{path} was made with other settings"
                rows.append(d); continue
            t0 = time.time()
            def answer(i, sys_text, user, max_tokens):
                seed = call_seed("flaky-gate", block, version, rep, conv["id"], i)
                return {"seed": seed, **eng.chat(sys_text, user, max_tokens, temperature, seed)}
            result, calls = agent.play(conv, system, ground, answer)
            d = {"block": block, "model": eng.repo, "revision": eng.revision, "temperature": temperature, "ground": ground, "version": version,
                 "group": plan.VERSIONS[version]["group"], "type": plan.VERSIONS[version]["type"], "prompt_sha256": plan.VERSIONS[version]["sha256"], "rep": rep,
                 "conv": conv["id"], "conv_sha256": conv_sha(conv), "category": conv["category"], "at": now(), "seconds": round(time.time() - t0, 3), "calls": calls, "result": result}
            f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
            rows.append(d); tick(d)
    return rows


rate = lambda rows: sum(r["result"]["pass"] for r in rows) / len(rows)
flips = lambda a, b: sum(x["result"]["pass"] != y["result"]["pass"] for x, y in zip(a, b))
ms = lambda rows: [c["ms"] for r in rows for c in r["calls"]]


def smoke(a):
    """Same agent, same model, temperature 0: the raw text should equal what the repository's last saved run got from the server."""
    eng, agent = Engine("7b"), Agent()
    print(f"model loaded in {eng.load_s:.1f}s", flush=True)
    saved = {c["id"]: c for c in json.loads((HERE / "agent/original/06-explicit-yes-baseline.json").read_text())["conversations"]}
    (RAW / "smoke").mkdir(parents=True, exist_ok=True)
    rows = one_run(eng, agent, "smoke", 0.0, "base", 1, load("original"), True)
    same = n = 0
    for r in rows:
        old = [t["nluRaw"] for t in saved[r["conv"]]["turns"] if t["nluRaw"]]
        new = [c["content"] for c in r["calls"]]
        n += len(old); same += sum(x == y for x, y in zip(old, new))
    lat = sorted(ms(rows))
    out = {"at": now(), "passed": sum(r["result"]["pass"] for r in rows), "of": len(rows), "raw_outputs_equal_to_saved_run": same, "raw_outputs": n, "ms_per_call_mean": round(sum(lat) / len(lat), 1), "ms_per_call_median": lat[len(lat) // 2]}
    if a.dev:  # generator check on the development set only
        for rep in range(1, a.dev + 1):
            t = time.time(); d = one_run(eng, agent, "dev", 0.7, "base", rep, load("dev"), True)
            print(f"dev run {rep}: {rate(d):.3f} in {time.time()-t:.0f}s, {len(ms(d))} calls, mean {sum(ms(d))/len(ms(d)):.0f} ms", flush=True)
    print(json.dumps(out, indent=1)); (HERE / "data/smoke.json").write_text(json.dumps(out, indent=1) + "\n")
    agent.close()
    if not n or same != n: sys.exit("PORT CHECK FAILED: the raw text is not the same as in the saved run.")


LOW, HIGH = 0.65, 0.98  # above 98% means at most 1 failure in 80


def pilot(a):
    check_freeze()
    if (STATE / "PILOT.json").exists():
        print("The pilot is already done:", (STATE / "PILOT.json").read_text())
        if json.loads((STATE / "PILOT.json").read_text())["decision"] != "go": sys.exit("PILOT GATE FAILED: the rule says stop.")
        return
    eng, agent, convs = Engine("7b"), Agent(), load("pilot")
    out = {"at": now(), "rule": f"mean pass rate of two base runs from {LOW} to {HIGH}", "arms": []}
    for block, ground in (("pilot", True), ("pilot-noground", False)):
        a1, a2 = (one_run(eng, agent, block, 0.7, "base", rep, convs, ground) for rep in (1, 2))
        r = (rate(a1) + rate(a2)) / 2; m = ms(a1 + a2)
        out["arms"].append({"ground": ground, "pass_rates": [rate(a1), rate(a2)], "mean": r, "disagreements": flips(a1, a2), "of": len(convs), "ms_per_call": round(sum(m) / len(m), 1), "calls": len(m)})
        print(f"pilot, grounding {'on' if ground else 'off'}: {rate(a1):.3f} and {rate(a2):.3f}, mean {r:.3f}, {flips(a1, a2)} of {len(convs)} differ", flush=True)
        out["decision"] = "go" if LOW <= r <= HIGH else "stop"; out["ground"] = ground; out["low_rerun_noise"] = out["arms"][-1]["disagreements"] <= 1  # fixes what the paper may say about repeats
        if r <= HIGH: break  # only a ceiling opens the second arm
    print("DECISION:", out["decision"], "with grounding", "on" if out["ground"] else "off")
    (STATE / "PILOT.json").write_text(json.dumps(out, indent=1) + "\n")
    agent.close()
    if out["decision"] != "go": sys.exit("PILOT GATE FAILED: the rule says stop.")


def check_freeze():
    fz = json.loads((STATE / "FREEZE.json").read_text())["files"]
    bad = [f for f in sorted(set(fz) | set(plan.frozen_files())) if not (HERE / f).exists() or fz.get(f) != plan.sha(f)]
    if bad: sys.exit("These files changed after the freeze: " + ", ".join(bad))


def freeze(a):
    if any((RAW / b).exists() for b in ("pilot", "pilot-noground", "A", "B", "C", "D")): sys.exit("Runs already exist. The plan cannot be frozen again.")
    (STATE / "FREEZE.json").write_text(json.dumps({"at": now(), "packages": {p: metadata.version(p) for p in ("mlx", "mlx-lm", "transformers", "numpy", "scipy")}, "files": {f: plan.sha(f) for f in plan.frozen_files()}}, indent=1) + "\n")
    print("frozen", len(plan.frozen_files()), "files")


def planned(block, n):
    """Conversations in a block. A repeat check plays only a quarter of them."""
    return sum(len(plan.select(block, v, r, range(n))) for v, r in plan.runs(block))


def minutes_expected(block, n):
    """From the seconds per conversation that block B really took. For the 3B model this is scaled by the ratio of the two models'
    times per call in data/timing_smoke.json, which was measured in one sitting."""
    t = json.loads((HERE / "data/timing_smoke.json").read_text())
    return block_state("B", n)[2] / planned("B", n) * planned(block, n) * t[plan.BLOCKS[block][0]]["ms_per_call"] / t["7b"]["ms_per_call"] / 60


def block_state(block, n):
    """(runs finished, runs planned, seconds spent) from the files on disk."""
    fin = sec = 0
    for v, r in plan.runs(block):
        rows = done_lines(RAW / block / f"{v}__r{r:02d}.jsonl")
        fin += len(rows) == len(plan.select(block, v, r, range(n))); sec += sum(d["seconds"] for d in rows.values())
    return fin, len(plan.runs(block)), sec


def main_runs(a):
    check_freeze()
    p = json.loads((STATE / "PILOT.json").read_text())
    if p["decision"] != "go": sys.exit("The pilot rule said stop.")
    convs, agent = load("main"), Agent()
    log = STATE / "BLOCKS.json"  # which optional blocks were started, and why
    state = json.loads(log.read_text()) if log.exists() else {}
    for block, (name, temperature, _) in plan.BLOCKS.items():
        if a and a.block and block != a.block: continue
        todo, eng = plan.runs(block), None
        if block in "CD":
            for b in "AB":
                fin, n, _ = block_state(b, len(convs))
                if fin < n: sys.exit(f"block {b} is not finished ({fin} of {n} runs), so block {block} cannot be planned")
        if block in "CD" and block not in state:
            spent = sum(block_state(b, len(convs))[2] for b in plan.BLOCKS) / 60
            need = minutes_expected(block, len(convs))
            state[block] = {"at": now(), "minutes_spent": round(spent, 1), "minutes_expected": round(need, 1), "budget": plan.BUDGET_MIN, "start": spent + need <= plan.BUDGET_MIN}
            log.write_text(json.dumps(state, indent=1) + "\n")
        if block in "CD" and not state[block]["start"]:
            print(f"block {block} skipped: {state[block]}", flush=True); continue
        for k, (version, rep) in enumerate(todo, 1):
            path = RAW / block / f"{version}__r{rep:02d}.jsonl"
            if len(done_lines(path)) == len(plan.select(block, version, rep, convs)): continue
            eng = eng or Engine(name)
            t = time.time(); rows = one_run(eng, agent, block, temperature, version, rep, convs, p["ground"])
            fin, n, sec = block_state(block, len(convs))
            print(f"block {block} run {k}/{n} {version} r{rep} done in {time.time()-t:.0f}s, about {sec / max(fin, 1) * (n - fin) / 60:.0f} min left in this block", flush=True)
        del eng
        print(f"block {block} complete", flush=True)
    agent.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(required=True)
    sub.add_parser("freeze").set_defaults(f=freeze)
    s = sub.add_parser("smoke"); s.add_argument("--dev", type=int, default=0); s.set_defaults(f=smoke)
    sub.add_parser("pilot").set_defaults(f=pilot)
    m = sub.add_parser("main"); m.add_argument("--block", choices=list("ABCD")); m.set_defaults(f=main_runs)
    a = ap.parse_args(); a.f(a)
