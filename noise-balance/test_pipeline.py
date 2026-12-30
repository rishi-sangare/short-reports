"""Tests on made-up judge answers and made-up student answers with known truth. No model needed.
Everything is written to a temporary folder. Run: python test_pipeline.py"""
import random, shutil, tempfile

import numpy as np

import analyze, build_sets, failures
from common import *

REC = {"World": .58, "Sports": .975, "Business": .95, "Sci/Tech": .30}     # like the first report's judge
WRONG_TO = {"World": "Business", "Sports": "World", "Business": "Sci/Tech", "Sci/Tech": "Business"}
ENV = {"code_sha": {"run.py": "x"}, "protocol_sha": "y"}


def fake_judge(labels, rng):
    return [t if rng.random() < REC[t] else (WRONG_TO[t] if rng.random() < .9 else "Health") for t in labels]


def make_root(acc, seed, miss=None):
    """Real design files, fake judge, fake students with the given true accuracy per condition.
    miss: another accuracy per condition for the test articles whose label the judge does not return."""
    root = Path(tempfile.mkdtemp()); rng = random.Random(seed)
    shutil.copytree(ROOT / "design", root / "design"); (root / "old").mkdir()
    shutil.copy(ROOT / "old/judge-3b-zero-shot.jsonl", root / "old")
    test = read_json(root / "design/test.json"); tj = fake_judge(test["labels"], rng)
    write_jsonl(root / "judge/test/part_0.jsonl", [{"row": i, "raw": r} for i, r in zip(test["rows"], tj)])
    for b in range(N_BLOCKS):
        d = read_json(root / f"design/block_{b:02d}.json"); raw = fake_judge(d["truth"], rng)
        for k in range(0, 2000, 500):
            write_jsonl(root / f"judge/block_{b:02d}/part_{k // 500}.jsonl", [{"row": i, "raw": r} for i, r in zip(d["rows"][k:k + 500], raw[k:k + 500])])
        build_sets.build(b, root); s = root / f"sets/block_{b:02d}.json"; n = len(read_json(s)["F"])
        shift = rng.gauss(0, .02)                                        # shared by the block, must cancel
        for c in conds_of(b):
            q = lambda j, l: shift + ((miss or acc)[c] if j != l else acc[c])
            write_jsonl(root / f"preds/b{b:02d}_{c}.jsonl", [{"row": i, "raw": l if rng.random() < q(j, l) else WRONG_TO[l]}
                                                             for i, l, j in zip(test["rows"], test["labels"], tj)])
            write_json(root / f"runs/b{b:02d}_{c}.json", {"seed": TRAIN_SEED + b, "loss": [{"train_loss": .1}], "n_train": n,
                                                          "set_sha": sha_file(s), "env": ENV})
    return root


def test_paired_by_hand():
    r = analyze.paired([1, 2, 3, 4, 5])                                  # mean 3, SD 1.5811, t(4) .975 = 2.7764
    assert np.allclose([r["mean"], r["sd"], *r["ci95"]], [3, 1.58114, 1.03676, 4.96324], atol=1e-4)
    assert abs(r["p_t"] - 0.013236) < 1e-5 and r["p_signflip"] == 2 / 32
    z = analyze.paired([1, -1, 1, -1]); assert z["mean"] == 0 and z["p_signflip"] == 1 and z["p_t"] == 1


def test_verdicts():
    v = lambda lo, hi, pt=.5, ps=.5, boot=(-1, 1): analyze.verdict({"ci95": [lo, hi], "p_t": pt, "p_signflip": ps}, boot)
    assert v(.1, 5)["code"] == "cost" and v(-5, -.1)["code"] == "benefit"
    assert v(-2.9, 2.9)["code"] == "none_shown_within_margin"
    assert v(-3.1, 1)["code"] == v(-1, 3.1)["code"] == "not_settled"
    assert v(.1, 5, .04, .06, (1, 4))["fragile"] and not v(.1, 5, .04, .04, (1, 4))["fragile"]
    x = v(.1, 5, .04, .04, (-.1, 4)); assert x["fragile"] and x["code"] == "cost"          # bootstrap includes 0
    assert not v(-.1, 5, .06, .06, (.1, 4))["fragile"]                                     # the other way round adds nothing
    assert "same" in v(-2, 2)["text"] and "same" in v(-4, 2)["text"] and "same" not in v(1, 2)["text"]


def test_known_effect():
    root = make_root(dict(F=.79, B=.82, C=.87, D=.88), 1); r = analyze.analyse(root, range(N_BLOCKS))
    p = r["primary"]; assert p["n"] == 15 and p["verdict"]["code"] == "cost" and p["ci95"][0] < 5 < p["ci95"][1] and abs(p["mean"] - 5) < 1.5
    s = r["exploratory"]["steps"]; assert s["C-B"]["n"] == 10 and s["C-B"]["diffs"] == p["diffs"][:10]
    for k, want in (("B-F", 3), ("D-C", 1), ("D-F", 9), ("C-B", 5)): assert abs(s[k]["mean"] - want) < 1.7, (k, s[k]["mean"])
    assert abs(s["B-F"]["mean"] + s["C-B"]["mean"] + s["D-C"]["mean"] - s["D-F"]["mean"]) < 1e-9
    # numbers recomputed by hand from the raw files
    t = read_json(root / "design/test.json"); ok = lambda f: np.array([a["raw"] == b for a, b in zip(read_jsonl(root / f), t["labels"])])
    assert r["accuracy"]["C"]["per_block"][3] == round(100 * ok("preds/b03_C.jsonl").mean(), 2)
    j = ok("judge/test/part_0.jsonl"); k = r["key_secondary"]["by_judge_on_test_article"]
    want = 100 * (ok("preds/b12_C.jsonl")[~j].mean() - ok("preds/b12_B.jsonl")[~j].mean())
    assert abs(k["not_returned"]["C-B"]["diffs"][12] - want) < 1e-3 and k["not_returned"]["articles"] == (~j).sum()
    mix = (k["not_returned"]["C-B"]["mean"] * (~j).sum() + k["returned"]["C-B"]["mean"] * j.sum()) / 1000; assert abs(mix - p["mean"]) < 1e-9
    f = r["filter"]["per_block"][0]; assert f["wrong_labels_before"] == 800 and f["error_rate"]["B"] == 0
    assert sum(map(sum, f["leftover_true_by_given"])) == f["wrong"] and r["gate_G4"]["pass"] and sum(f["kept_by_label"]) == f["n"]
    m = f["not_returned_C"]; assert sum(x["another_class"] + x["unreadable"] for x in m.values()) == f["positions_changed_B_to_C"]
    assert [x["articles"] for x in m.values()] == f["kept_by_label"]
    for l, x, q in zip(LABELS, f["not_returned_block"].values(), f["judge_recall"]): assert abs(1 - (x["another_class"] + x["unreadable"]) / 500 - q) < 1e-9, l
    m = f["not_returned_dropped_correct"]; assert sum(x["another_class"] + x["unreadable"] for x in m.values()) == f["correct_dropped"]
    analyze.tables(r)
    # a missing run takes out its block, everywhere
    (root / "preds/b07_F.jsonl").unlink(); (root / "preds/b11_B.jsonl").unlink(); r = analyze.analyse(root, range(N_BLOCKS))
    assert r["blocks_left_out"] == {7: ["F missing"], 11: ["B missing"]} and not r["complete"]
    assert r["primary"]["n"] == 13 and r["exploratory"]["steps"]["D-F"]["n"] == 9; analyze.tables(r)
    # runs from other code, another set file or another size are refused
    for key, bad in (("env", {"code_sha": {"run.py": "z"}, "protocol_sha": "y"}), ("env", {"code_sha": {"run.py": "x"}, "protocol_sha": "q"}), ("set_sha", "z"), ("n_train", 5)):
        q = root / "runs/b02_C.json"; old = read_json(q); write_json(q, {**old, key: bad})
        try: analyze.analyse(root, range(N_BLOCKS)); raise SystemExit(f"{key} was not noticed")
        except AssertionError: write_json(q, old)
    shutil.rmtree(root)


def test_no_effect_and_reverse():
    root = make_root(dict.fromkeys(CONDS, .85), 2); r = analyze.analyse(root, range(N_BLOCKS))["primary"]
    assert r["ci95"][0] < 0 < r["ci95"][1] and r["verdict"]["code"] == "none_shown_within_margin"; shutil.rmtree(root)
    root = make_root(dict(F=.80, B=.88, C=.83, D=.85), 3); r = analyze.analyse(root, range(N_BLOCKS))["primary"]
    assert r["verdict"]["code"] == "benefit"; shutil.rmtree(root)


def test_hidden_effect():
    """C gains on articles the judge misses and loses on the others: small in accuracy, clear in the key secondary."""
    root = make_root(dict(F=.9, B=.96, C=.93, D=.93), 4, miss=dict(F=.4, B=.45, C=.55, D=.55)); r = analyze.analyse(root, range(N_BLOCKS))
    k = r["key_secondary"]["by_judge_on_test_article"]
    assert abs(r["primary"]["mean"]) < 2 and k["not_returned"]["C-B"]["ci95"][0] > 5 and k["returned"]["C-B"]["ci95"][1] < 0; shutil.rmtree(root)


def test_false_alarm_rate():
    rng = np.random.default_rng(0); r = [analyze.paired(rng.normal(0, 4.5, N_BLOCKS)) for _ in range(1500)]
    t = np.mean([x["p_t"] < .05 for x in r]); f = np.mean([x["p_signflip"] < .05 for x in r])
    assert .035 < t < .065 and .035 < f < .065, (t, f)
    assert np.allclose([x["p_t"] < .05 for x in r], [not x["ci95"][0] <= 0 <= x["ci95"][1] for x in r])


def test_power_table():
    """The table in PROTOCOL.md section 6, by simulation with the function that is used on the real data."""
    rng = np.random.default_rng(1); plan = (ROOT / "PROTOCOL.md").read_text()
    for sd, half, *power in ((3, 1.7, 67, 95, 100, 100), (4, 2.2, 44, 77, 95, 99), (4.5, 2.5, 36, 67, 89, 98), (5, 2.8, 30, 58, 82, 95)):
        assert f"| {sd} | {half} | " + " | ".join(f"{p}%" for p in power) + " |" in plan
        assert abs(analyze.stats.t.ppf(.975, 14) * sd / 15 ** .5 - half) < .06
        for gap, p in zip((2, 3, 4, 5), power):
            x = rng.normal(gap, sd, (20000, 15)); t = x.mean(1) / (x.std(1, ddof=1) / 15 ** .5)
            assert abs(100 * (np.abs(t) > analyze.stats.t.ppf(.975, 14)).mean() - p) < 1.6, (sd, gap)


def test_C_is_a_random_sample():
    """C is built from B in place. Over many draws it must behave like a plain random sample of each class."""
    d = read_json(ROOT / "design/block_00.json"); rng = random.Random(5); T = d["truth"]
    judge = [None if x == "Health" else x for x in fake_judge(T, rng)]; n = len(T); reps = 1500
    right = np.array([a == b for a, b in zip(judge, T)]); sci = np.array([t == "Sci/Tech" for t in T])
    pool = right[sci].mean(); expect, seen, share, size, same = np.zeros(n), np.zeros(n), [], [], []
    for s in range(reps):
        given = noisy(T, random.Random(s)); x = build_sets.make_sets(d["rows"], T, given, judge, s); build_sets.check(x, T, given, judge)
        cnt = {l: sum(q == l for _, q in x["C"]) for l in LABELS}
        for i, _ in x["C"]: seen[i] += 1
        expect += [cnt[t] / PER_CLASS for t in T]
        mine = [i for i, l in x["C"] if l == "Sci/Tech"]; share.append(right[mine].mean()); size.append(len(mine)); same.append(np.mean([a == b for a, b in zip(x["B"], x["C"])]))
    for l in LABELS:                                                     # each article equally often, whatever the judge said
        for r in (True, False):
            k = np.array([t == l for t in T]) & (right == r); assert abs(seen[k].sum() / expect[k].sum() - 1) < .015, (l, r)
    m = np.mean(size); var = pool * (1 - pool) / m * (PER_CLASS - m) / (PER_CLASS - 1)       # hypergeometric spread
    assert abs(np.mean(share) - pool) < .005 and abs(np.var(share) / var - 1) < .15, (np.var(share), var)
    z = (seen[sci] - expect[sci]) / np.sqrt(expect[sci] * (1 - expect[sci] / reps)); assert .85 < z.std() < 1.15, z.std()
    assert .78 < np.mean(same) < .88, np.mean(same)


def noisy(labels, rng):
    from build_blocks import add_noise
    return add_noise(labels, rng)


def test_failures():
    d = Path(tempfile.mkdtemp())
    assert not failures.note(1, d)                                       # no run open: a general fault
    for k in range(MAX_FAILS):
        assert not failures.gave_up(3, d); failures.start("b03_C", d); assert failures.note(1, d)
    assert failures.gave_up(3, d) == ["C"] and not failures.gave_up(4, d)
    failures.start("b04_B", d); failures.finish(d); assert not failures.note(1, d) and len(failures.log(d)) == MAX_FAILS; shutil.rmtree(d)


def test_design():
    te = read_json(ROOT / "design/test.json"); seen = set()
    for b in list(range(N_BLOCKS)) + [SMOKE_BLOCK]:
        d = read_json(ROOT / f"design/block_{b:02d}.json"); assert not seen & set(d["rows"]); seen |= set(d["rows"])
        assert sum(a != g for a, g in zip(d["truth"], d["given"])) == 800
    assert len(seen) == 32000 and len(set(te["rows"])) == 1000
    assert sum(len(conds_of(b)) for b in range(N_BLOCKS)) == 50


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("ok", k, flush=True)
