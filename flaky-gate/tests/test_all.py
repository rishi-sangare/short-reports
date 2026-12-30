"""python tests/test_all.py    Checks on made-up data with known answers. No model, no real results."""
import json, pathlib, sys, tempfile
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(HERE))
import analyze, plan, run, stats as st
from engine import call_seed

convs = json.loads((HERE / "data/main.json").read_text()); C = len(convs)


def write_raw(folder, chance, rng, blocks="ABCD"):
    """Raw files in the real format. chance(block, version) gives 100 pass chances."""
    for block in blocks:
        name, T, want = plan.BLOCKS[block]
        for v, reps in want.items():
            p = chance(block, v)
            for rep in range(1, reps + 1):
                f = pathlib.Path(folder) / block / f"{v}__r{rep:02d}.jsonl"; f.parent.mkdir(parents=True, exist_ok=True)
                with open(f, "w") as h:
                    for i, c in plan.select(block, v, rep, list(enumerate(convs))):
                        ok = bool(rng.random() < p[i])
                        h.write(json.dumps({"block": block, "model": name, "revision": "x", "temperature": T, "ground": True, "version": v, "group": plan.VERSIONS[v]["group"], "type": plan.VERSIONS[v]["type"], "prompt_sha256": plan.VERSIONS[v]["sha256"], "rep": rep, "conv": c["id"], "category": c["category"], "seconds": 1.0,
                            "calls": [{"seed": call_seed("flaky-gate", block, v, rep, c["id"], 0), "content": v, "ms": 1.0, "hitLimit": False}], "result": {"pass": ok, "critical": [] if ok or c["category"] != "opt_out" else ["optout_honoured"], "turns": [{"parseError": None, "error": None}]}}) + "\n")


# 1. formulas against counting by hand
rng = np.random.default_rng(0); b = rng.integers(0, 2, (5, 7)); e = rng.integers(0, 2, (3, 2, 7))
hand_w = np.array([np.mean([b[i, c] != b[j, c] for i in range(5) for j in range(i)]) for c in range(7)]); assert np.allclose(st.within(b), hand_w)
hand_x = np.array([[np.mean([b[i, c] != e[k, j, c] for i in range(5) for j in range(2)]) for c in range(7)] for k in range(3)]); assert np.allclose(st.cross(b[None], e), hand_x)
assert abs(st.paired_exact_p(np.ones(10, int), np.array([0] * 5 + [1] * 5)) - 1 / 32) < 1e-12 and st.paired_exact_p(np.ones(3, int), np.ones(3, int)) == 1
assert abs(st.paired_exact_p(np.array([1, 1, 1, 0]), np.array([0, 0, 0, 1])) - 5 / 16) < 1e-12  # 3 lost, 1 gained: P(X>=3 of 4) = 5/16
# the interval for scenarios draws both copies together; one group per conversation gives the plain interval
D = np.random.default_rng(3).normal(size=(4, 20)); G = np.arange(20) // 2
assert st.two_way_interval(D, 200) == st.two_way_interval(D, 200, groups=np.arange(20))
half = np.repeat(D[:, ::2], 2, axis=1); assert np.allclose(st.two_way_interval(half, 200, groups=G), st.two_way_interval(D[:, ::2], 200))  # exact copies add nothing
b2, e2, _ = st.fake(np.random.default_rng(4), hit=0.05, twins=True); g2 = np.arange(100) % 50; x = st.added_against_rerun(b2, e2, g2, 500)
assert abs(x["added_by_edits"] + x["rerun"] - st.cross(b2[None], e2).mean()) < 1e-12 and abs(x["ratio"] - x["added_by_edits"] / x["rerun"]) < 1e-12 and np.allclose(x["added_interval95"], st.two_way_interval(st.excess(b2, e2), 500, groups=g2))
x = st.added_against_rerun(np.ones((6, 10), int), np.ones((3, 2, 10), int), np.arange(10) // 2, 50); assert x["ratio"] is None and x["rerun"] == 0
# gate comparison: no difference, and all edits blocked
off = 1 - np.eye(5); x = st.gate_difference(off, np.ones((3, 2, 5)), 200); assert abs(x["difference"]) < 1e-12 and np.allclose(x["interval95"], 0)
x = st.gate_difference(0 * off, np.ones((3, 2, 5)), 200); assert x["difference"] == 1 and x["rerun_rate"] == 0
rr = np.random.default_rng(7).integers(0, 2, (5, 5)) * 1.0; x = st.gate_difference(rr, np.zeros((3, 2, 5)), 200); assert abs(x["rerun_rate"] - np.mean([rr[i, j] for i in range(5) for j in range(5) if i != j])) < 1e-12
lo, hi = st.wilson(0, 12); assert lo < 1e-9 and abs(hi - 0.2425) < 1e-3
# 2. the estimate has the right mean: (p - q)^2
p, q = 0.8, 0.5; x = [st.excess(np.random.default_rng(s).random((8, 100)) < p, np.random.default_rng(10**6 + s).random((12, 2, 100)) < q).mean() for s in range(400)]; assert abs(np.mean(x) - 0.09) < 0.002, np.mean(x)
# 3. variance split finds planted parts
sh = np.random.default_rng(5).normal(-0.02, 0.05, 4000); g = np.random.default_rng(6)
v = st.variance_split((g.random((200, 100)) < 0.7).astype(int), (g.random((4000, 2, 100)) < (0.7 + sh)[:, None, None]).astype(int))
assert abs(v["rerun_var"] - 0.0021) < 1e-4 and abs(v["edit_var"] - 0.0025) < 3e-4 and abs(v["mean_shift"] + 0.02) < 0.005, v
assert abs(st.margin({"rerun_var": 0.0021, "edit_var": 0, "mean_shift": 0}, 1)[1] - 1.6449 * (0.0042 ** 0.5)) < 1e-4
print("formulas ok")

prof = st.fake_profile(np.random.default_rng(11), C)
with tempfile.TemporaryDirectory() as d:
    # 4. no effect: noise only
    write_raw(f"{d}/null", lambda b, v: prof if b == "A" else (prof > 0.5).astype(float), np.random.default_rng(1)); R = analyze.analyze(f"{d}/null", f"{d}/o1", quick=True); a = R["A"]["primary"]
    print("no effect :", a); assert a["p_one_sided"] > 0.05 and a["added_interval95"][0] <= 0 and "none_found" in a["conclusion"] and not a["more_than_reruns"]
    z = R["B_and_D"]; assert z["repeat_check"] == {"conversations": 25, "flipped": 0, "with_any_text_change": 0, "exact": True} and z["harmless_summary"]["edits"] == 12 and z["harmless_summary_with_block_D"]["edits"] == 24 and z["harmless_summary"]["max_flipped"] == 0 and sum(x["group"] == "regression" for x in z["versions"].values()) == 8
    assert not any(x["blocked"] for x in z["harmless_summary"]["gates"].values())
    # 5. a planted effect with an exact answer: base always passes; each edit always fails its own 5 conversations; regressions always fail 20
    def chance(block, v):
        out = np.ones(C); g = plan.VERSIONS[v]["group"]
        if g == "harmless": k = plan.EDITS.index(v); out[[(k * 4 + j) % C for j in range(5)]] = 0
        if g == "regression": out[:20] = 0
        return out
    write_raw(f"{d}/hit", chance, np.random.default_rng(2)); R = analyze.analyze(f"{d}/hit", f"{d}/o2", quick=True); a = R["A"]["primary"]; x = R["A"]["exploratory"]
    print("known hit :", a); assert abs(a["added_by_edits"] - 0.05) < 1e-9 and a["p_one_sided"] < 0.01 and a["added_interval95"][0] > 0 and a["conclusion"] == "edits_add_disagreement" and a["rerun"] == 0 and a["ratio"] is None and a["more_than_reruns"]
    assert abs(x["variance"]["mean_shift"] + 0.05) < 1e-9 and x["variance"]["edit_var"] < 1e-12 and x["gates_reruns"]["any_drop"]["blocked"] == 0 and x["gates_harmless"]["any_drop"]["rate"] == 1 and x["gates_harmless"]["paired_test"]["rate"] == 1
    assert all(abs(m["drop"] - 0.2) < 1e-9 and m["drop_interval95"][0] > 0.05 for m in x["regressions"].values()) and abs(x["gates_harmless_minus_reruns"]["any_drop"]["difference"] - 1) < 1e-9
    z = R["B_and_D"]; assert z["harmless_summary"]["mean_flipped"] == 5 and all(m["lost"] == 20 and m["stands_out"] for m in z["versions"].values() if m["group"] == "regression")
    # 6. an unfinished run is refused, and accepted only as partial
    f = pathlib.Path(d) / "hit/A/base__r06.jsonl"; f.write_text("\n".join(f.read_text().splitlines()[:50]) + "\n")
    try: analyze.analyze(f"{d}/hit", f"{d}/o3", quick=True); raise AssertionError("accepted an unfinished run")
    except SystemExit: pass
    assert analyze.analyze(f"{d}/hit", f"{d}/o3", partial=True, quick=True)["partial"]
    # 7. optional blocks may be missing
    write_raw(f"{d}/two", chance, np.random.default_rng(3), "AB"); R = analyze.analyze(f"{d}/two", f"{d}/o4", quick=True); assert R["B_and_D"]["harmless_summary"]["edits"] == 12 and "C" not in R and "harmless_summary_with_block_D" not in R["B_and_D"]
    # the pilot decides whether the table on repeats is shown; every row of the conclusion table can be reached
    (pathlib.Path(d) / "P.json").write_text('{"low_rerun_noise": true}'); analyze.analyze(f"{d}/two", f"{d}/o5", quick=True, pilot=pathlib.Path(d) / "P.json")
    assert "Not shown: reruns hardly differed" in (pathlib.Path(d) / "o5/tables.md").read_text() and "| runs | reruns only" in (pathlib.Path(d) / "o4/tables.md").read_text()
    assert [analyze.conclude(*x) for x in ((0.01, (0.001, 0.02)), (0.01, (-0.001, 0.02)), (0.2, (-0.001, 0.004)), (0.2, (-0.001, 0.006)))] == ["edits_add_disagreement", "edits_add_disagreement_size_unclear", "none_found_and_below_smallest", "none_found_but_not_ruled_out"]
    # 8. resume: a half-written last line is dropped and only the missing conversations are played
    class FakeEngine: repo, revision = "m", "x"; chat = lambda self, s, u, m, t, seed: {"content": "{}", "ms": 1.0}
    class FakeAgent:
        n = 0
        def play(self, conv, system, ground, answer): self.n += 1; return {"pass": True, "critical": [], "turns": []}, [answer(0, system, "u", 160)]
    run.RAW = pathlib.Path(d) / "resume"; ag = FakeAgent()
    full = run.one_run(FakeEngine(), ag, "A", 0.7, "base", 1, convs, True); assert ag.n == C and run.block_state("A", C)[:2] == (1, 34)
    f = run.RAW / "A/base__r01.jsonl"; f.write_text("\n".join(f.read_text().splitlines()[:40]) + '\n{"block": "A", "conv": "ma')
    again = run.one_run(FakeEngine(), ag, "A", 0.7, "base", 1, convs, True); assert ag.n == C + 60 and [r["calls"][0]["seed"] for r in again] == [r["calls"][0]["seed"] for r in full]
    n = ag.n; chk = run.one_run(FakeEngine(), ag, "B", 0.0, "base", 2, convs, True); assert ag.n == n + 25 and [r["conv"] for r in chk] == [c["id"] for c in convs[::4]] and run.block_state("B", C)[0] == 1
    # the time expected for the 3B block comes from the 3B's own time per call
    t = json.loads((HERE / "data/timing_smoke.json").read_text()); ratio = t["3b"]["ms_per_call"] / t["7b"]["ms_per_call"]; was = run.block_state
    run.block_state = lambda b, n: (0, 0, 1725 * 1.6); assert abs(run.minutes_expected("C", C) - 1325 * 1.6 * ratio / 60) < 1e-9 and abs(run.minutes_expected("D", C) - 1600 * 1.6 / 60) < 1e-9; run.block_state = was
    # 9. the whole runner with the real shop agent and a stand-in model: pilot rule, blocks, time budget
    class Stub:
        def __init__(self, name): self.repo, self.revision = name, "x"
        def chat(self, s, u, m, t, seed): return {"content": answers[u.rsplit('Shopper: "', 1)[1][:-1]] if good(seed) else '{"intent":"other","items":[],"address":null}', "ms": 1.0, "promptTokens": 1, "completionTokens": 1, "model": "stub", "hitLimit": False}
    allsets = {k: json.loads((HERE / f"data/{k}.json").read_text()) for k in ("pilot", "main")}
    answers = {t["say"]: json.dumps(t["oracle"]) for s in allsets.values() for c in s for t in c["turns"]}
    run.Engine, run.check_freeze = Stub, lambda: None
    for name, good, want in (("ceiling", lambda s: True, ("stop", False)), ("middle", lambda s: s % 14 > 0, ("go", True)), ("floor", lambda s: s % 2 > 0, ("stop", True))):
        run.STATE = run.RAW = pathlib.Path(d) / f"state-{name}"; run.STATE.mkdir()
        for again in range(2):  # a stop must also end the script with an error, the second time as well
            try: run.pilot(None); code = 0
            except SystemExit as x: code = x.code
            got = json.loads((run.STATE / "PILOT.json").read_text()); assert (got["decision"], got["ground"]) == want and bool(code) == (want[0] == "stop"), (got, code)
    run.load = lambda name: allsets[name][::25]; run.STATE = run.RAW = pathlib.Path(d) / "state-middle"; good = lambda s: True; plan.BUDGET_MIN = 1e9; import types
    try: run.main_runs(types.SimpleNamespace(block="C")); raise AssertionError("planned block C before A and B")
    except SystemExit as x: assert "not finished" in str(x.code)
    for b in "ABCD": run.main_runs(types.SimpleNamespace(block=b))
    assert all(run.block_state(b, 4)[0] == len(plan.runs(b)) for b in plan.BLOCKS)
    good = lambda s: s % 14 > 0; run.STATE = run.RAW = pathlib.Path(d) / "state-tight"; run.STATE.mkdir(); (run.STATE / "PILOT.json").write_text('{"decision": "go", "ground": true}'); plan.BUDGET_MIN = 0; run.main_runs(None)
    assert not (run.RAW / "C").exists() and not (run.RAW / "D").exists() and (run.RAW / "B").exists()
# 10. the plan and the data
assert {b: len(plan.runs(b)) for b in plan.BLOCKS} == {"A": 34, "B": 18, "C": 14, "D": 16} and {b: run.planned(b, 100) for b in plan.BLOCKS} == {"A": 3400, "B": 1725, "C": 1325, "D": 1600}
assert len({call_seed("flaky-gate", b, v, r, c["id"], i) for b in "AB" for v, r in plan.runs(b) for c in convs for i in range(4)}) > 0.999 * 52 * 100 * 4
S = {k: json.loads((HERE / f"data/{k}.json").read_text()) for k in ("original", "dev", "pilot", "main")}; key = lambda c: (c["campaign"], *[t["say"].lower() for t in c["turns"]])
keys = [key(c) for s in S.values() for c in s]; assert len(keys) == len(set(keys)) == 220
assert all(sum(c["category"] == k for c in S["main"]) == 10 for k in {c["category"] for c in S["main"]})
pairs = {}; [pairs.setdefault((c["category"], c["scenario"]), []).append(c["id"]) for c in S["main"]]; assert len(pairs) == 50 and {len(v) for v in pairs.values()} == {2}
print("all tests passed")
