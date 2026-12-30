"""analyze.py on made-up predictions with a known answer, no model needed."""
import json, os, random, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import numpy as np
from analyze import KINDS, analyze, gate2, kind, one_frame, score_rows, without_op
from frames import FRAMES, OLD, OPS, REPAIR, UNSEEN, render
from schedule import runs
from stats import decide, interval, signflip


def fake_test():
    rows = []
    n = {**{f: 15 for f in OLD}, **{f: 10 for o in OPS for f in REPAIR[o]}, **{f: 30 for o in OPS for f in UNSEEN[o]}}
    for f, k in n.items():
        for i in range(k):
            facts = {"names": [f"aName{i}", f"bName{i}", f"cName{i}"], "error": f"bad thing {i}.", "file": f"file{i}.go", "dir": "pkg/x", "repo": "etcd",
                     "receiver": f"rType{i}", "method": f"doIt{i}", "lang": "go"}
            rows.append({"rid": f"{f}-{i}", "id": f"{f}-{i}", "frame": f, "op": FRAMES[f][0], "request": "x", "query": render(f, facts)})
    return rows


def make(acc, seed=0, filesets=True):
    """acc(run, item) -> probability of a right answer. Wrong answers drop the operator."""
    root, rng = tempfile.mkdtemp(), random.Random(seed)
    for d in ("data", "raw/preds", "raw/meta"):
        os.makedirs(f"{root}/{d}")
    T = fake_test()
    open(f"{root}/data/test.jsonl", "w").write("".join(json.dumps(t) + "\n" for t in T))
    seen = {}
    for r in runs():
        with open(f"{root}/raw/preds/{r['name']}.jsonl", "w") as fh:
            for t in T:
                q = t["query"] if rng.random() < acc(r, t) else (without_op(t["query"], t["op"]) if t["op"] else "sym:Wrong")
                fh.write(json.dumps({"rid": t["rid"], "raw": "`" + q + "`\nextra text"}) + "\n")
                seen[q] = seen[t["query"]] = 1
        json.dump({"total_s": 1, "train_s": 1, "loss": [{"train_loss": 0.1}]}, open(f"{root}/raw/meta/{r['name']}.json", "w"))
    if filesets:
        for t in T:
            if t["op"]:
                seen[without_op(t["query"], t["op"])] = 1
        json.dump({q: [True, 1, q] for q in seen}, open(f"{root}/raw/filesets.json", "w"))
    return root


base = lambda t: 0.95 if t["op"] is None else 0.0


def test_exact_counts():
    """Fixed answers: spread gets items 0-23 of every unseen frame right, one-frame gets 0-14. Difference is exactly 9/30."""
    def acc(r, t):
        i = int(t["rid"].rsplit("-", 1)[1])
        if t["op"] is None:
            return 1
        return float(i < {"spread": 24, "one": 15, "zero": 0}[r["arm"]])
    r = analyze(make(acc))
    p = r["primary"]
    assert (p["spread"], p["one_frame"], p["difference"]) == (0.8, 0.5, 0.3)
    assert p["seed_differences"] == [0.3] * 8 and p["p_signflip_not_used"] == round(2 / 256, 5) and p["verdict"] == "spread_better"
    e = r["per_run"]["one-d40-s0"]
    assert e["unseen_exact"] == {"k": 135, "n": 270, "p": 0.5} and e["old_exact"]["k"] == 90
    assert e["or"]["wrong"] == 45 and e["or"]["wrong_but_valid_and_operator_missing"] == 45
    assert e["or"]["overuse"]["k"] == 0 and e["or"]["trained_frame"] == one_frame("or", 0) == "or_dir_repo"
    assert e["or"]["trained_frame_exact"]["n"] == 10 and e["or"]["other_three_frames_exact"]["n"] == 30
    assert r["gates"]["gate1_old_shapes"]["passed"] and all(v["passed"] for v in r["gates"]["gate2_operator_unknown"].values())
    assert e["unseen_same_files"]["k"] == 135 and r["blind_to_dropped_operator"]["or"]["k"] == 0
    assert len(r["runs_found"]) == 28
    k = r["answer_kinds"]
    assert k["spread:lang"] == dict(zip(KINDS, (576, 0, 144, 0))) and k["one:or"] == dict(zip(KINDS, (360, 0, 360, 0)))
    c = r["one_frame_by_combination"]
    assert [x["seeds"] for x in c] == [[0, 4], [1, 5], [2, 6], [3, 7]] and c[0]["frames"] == ["or_dir_repo", "nt_term_repo", "la_err"] and c[0]["unseen_exact"] == [0.5, 0.5]
    assert p["operator_clause_moves_the_same_way"] and "primary_without_known_operators" not in r


def test_known_effect_is_found():
    r = analyze(make(lambda r, t: base(t) if t["op"] is None else {"spread": 0.7, "one": 0.45, "zero": 0.02}[r["arm"]], 1))
    p = r["primary"]
    assert p["verdict"] == "spread_better" and p["ci95"][0] < 0.25 < p["ci95"][1], p


def test_reverse_effect():
    p = analyze(make(lambda r, t: base(t) if t["op"] is None else {"spread": 0.4, "one": 0.65, "zero": 0.02}[r["arm"]], 2))["primary"]
    assert p["verdict"] == "one_frame_better", p


def test_no_effect():
    """No true difference: over 200 made-up experiments the rule must cry 'better' about 5% of the time or less."""
    bad = {"spread_better": 0, "one_frame_better": 0}
    r = analyze(make(lambda r, t: base(t) if t["op"] is None else {"spread": 0.6, "one": 0.6, "zero": 0.02}[r["arm"]], 3))
    assert r["primary"]["verdict"] == "no_difference_of_10_points", r["primary"]
    rng, F = np.random.default_rng(0), np.repeat(np.arange(9), 30)
    hits = 0
    for _ in range(1000):
        q = 1 / (1 + np.exp(-(rng.normal(0, 1.5, 270) + rng.normal(0, 0.7, (2, 8, 9))[:, :, F])))
        y = (rng.random((2, 8, 270)) < q).astype(float)
        _, lo, hi, _, _ = interval(y[1] - y[0], F)
        hits += lo > 0 or hi < 0
    assert hits / 1000 < 0.07, hits
    print("   false alarms with no effect:", hits, "of 1000")


def test_noisy_seeds_are_inconclusive():
    """Big swings between seeds and a middling mean must not be called a result."""
    sw = [0.5, -0.4, 0.45, -0.3, 0.35, -0.35, 0.4, -0.25]
    p = analyze(make(lambda r, t: base(t) if t["op"] is None else 0.5 + (sw[r["seed"]] / 2 if r["arm"] == "spread" else -sw[r["seed"]] / 2 if r["arm"] == "one" else -0.5), 4))["primary"]
    assert p["verdict"] == "inconclusive", p


def test_ceiling_and_missing():
    p = analyze(make(lambda r, t: 0.99 if r["arm"] != "zero" else base(t), 5))["primary"]
    assert p["verdict"] == "floor_or_ceiling", p
    root = make(lambda r, t: 0.5, 6)
    os.remove(f"{root}/raw/preds/one-d40-s3.jsonl")
    assert analyze(root)["primary"]["verdict"] == "runs missing"


def test_only_or_can_move():
    """Two operators at the ceiling must not hide a difference in the third, nor the lack of one."""
    def world(gain, seed):
        return analyze(make(lambda r, t: base(t) if t["op"] is None else 0.01 if r["arm"] == "zero" else 0.99 if t["op"] != "or" else 0.45 + gain * (r["arm"] == "spread"), seed))
    r = world(0.18, 7)
    assert r["primary"]["operators_at_floor_or_ceiling"] == {"notest": "ceiling", "lang": "ceiling"}
    assert r["primary"]["verdict"] != "no_difference_of_10_points" and r["by_operator"]["or"]["difference"] > 0.1 and r["by_operator"]["or"]["stuck"] is None


def test_rule():
    ok, up, wide, top = (.6, .6, -.05, .05), (.7, .5, .1, .3), (.6, .55, -.06, .16), (.99, .98, -.01, .02)
    three = lambda *x: dict(zip(OPS, x))
    assert decide(ok, three(ok, ok, ok)) == "no_difference_of_10_points"
    assert decide(ok, three(ok, top, top)) == "no_difference_of_10_points"
    assert decide(ok, three(wide, top, top)) == decide(ok, three(up, top, top)) == "pooled_small_but_operators_differ_or_not_settled"
    assert decide(top, three(top, top, top)) == decide((.66, .66, -.01, .01), three((.01, .02, 0, 0), top, top)) == "floor_or_ceiling"
    assert decide(up, three(up, up, wide)) == "spread_better" and decide((.5, .7, -.3, -.1), three(ok, ok, ok)) == "one_frame_better"
    assert decide(wide, three(ok, ok, ok)) == "inconclusive"


def test_answer_kinds_and_gate2():
    def one(frame, pred):
        t = next(x for x in fake_test() if x["frame"] == frame)
        return kind(score_rows([t], {t["rid"]: pred})[0])
    A, B, C, D = KINDS
    n = "repo:^etcd$"
    assert one("nt_U_err_repo", '"bad thing 0\\\\." ' + n + " -file:_test\\.go$") == A
    assert one("nt_U_err_repo", 'wrong -file:_test\\.go$ ' + n) == B and one("nt_U_err_repo", '"bad thing 0\\\\." -file:_test\\.go$') == B
    assert one("nt_U_err_repo", '"bad thing 0\\\\." ' + n) == C and one("nt_U_err_repo", '"bad thing 0\\\\." -file:_test.go ' + n) == C
    assert one("nt_U_err_repo", '"bad thing 0\\\\."') == D and one("nt_U_err_repo", "(broken") == D
    assert one("or_U_three_repo", "aName0|bName0|cName0 " + n) == A and one("or_U_three_repo", "(aName0 or bName0 or cName0)") == B
    assert one("or_U_three_repo", "(aName0 or bName0) " + n) == C and one("or_U_three_repo", "aName0 " + n) == C
    assert one("or_U_three_repo", "aName0 or bName0 or cName0 " + n) == D      # the repository is tied to the last name only
    assert one("la_U_fname", "lang:go type:file file:file0\\.go$") == A and one("la_U_fname", "type:file file:file0\\.go$") == C
    # an operator the model already writes, inside queries that are wrong for another reason, must fail gate 2
    T = fake_test()
    rows = score_rows(T, {t["rid"]: t["query"] + " case:yes" if t["op"] == "notest" else "x" for t in T})
    g = gate2([rows])
    assert g["notest"] == {"operator_clause_right": 1.0, "exact": 0.0, "pass_mark": 0.3, "passed": False} and g["or"]["passed"] and g["lang"]["passed"]
    root = make(lambda r, t: base(t) if t["op"] is None else 1 if t["op"] == "notest" else {"spread": .7, "one": .4, "zero": 0}[r["arm"]], 8)
    r = analyze(root)
    w = r["primary_without_known_operators"]
    assert w["left_out"] == ["notest"] and abs(w["difference"] - 1.5 * r["primary"]["difference"]) < 2e-4
    assert "failed gate 2" in open(root + "/tables.md").read()


def test_interval_by_hand():
    """All items the same, seeds differ. Repeats s and s+4: run variance is the mean of (difference^2 / 2), over 8 runs, 4 df.
    Equal repeats with very different frame combinations leave no run noise at all."""
    from scipy import stats as st
    s = np.array([.1, .2, .3, .1, .2, .3, .2, .2])
    F = np.repeat(np.arange(9), 30)
    m, lo, hi, se, p = interval(np.repeat(s[:, None], 270, 1), F)
    want = np.sqrt((.01 / 2 + .01 / 2 + .01 / 2 + .01 / 2) / 4 / 8)
    assert abs(se - want) < 1e-12 and abs(hi - lo - 2 * st.t.ppf(.975, 4) * want) < 1e-12 and abs(m - .2) < 1e-9 and p < 0.05
    m, lo, hi, se, _ = interval(np.repeat(np.array([0, .5, .1, .4] * 2)[:, None], 270, 1), F)
    assert se <= 1e-6 and abs(m - .25) < 1e-9


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k, flush=True)
