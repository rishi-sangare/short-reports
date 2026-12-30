"""Checks analyze.py on made-up answers whose true values are known. No model.

    python tests/test_analyze.py
"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import numpy as np
from analyze import KINDS, NK, auroc, contrasts, decide, loose, rates, sensitivity, sign_flip, t_interval, threshold
from common import DATA, FOLDS, clauses, fields, keeps_filters, read_jsonl, write_json, write_jsonl

TEST, VALID = (read_jsonl(os.path.join(DATA, p + ".jsonl")) for p in ("test", "valid"))
BIGREQ = json.load(open(os.path.join(DATA, "big_requests.json")))


def score(u):              # any rising function works, only the order matters
    return np.log(np.clip(u, 1e-9, 1))


def fake_raw(d, rng, power, ranking, broken=False):
    """Familiar requests: uniform scores, so the true rate is 0.20 for every kind and model. Hidden requests:
    u ** power, whose true rate is 0.2 ** (1 / power). power = ln .2 / ln .5 gives a true rate of exactly 0.50.
    ranking='perfect' makes the lowest half of the hidden scores wrong; 'none' makes right/wrong a coin flip."""
    search = {}
    def note(q, key, n=1):
        search[q] = {"query": q, "status": "ok", "n_files": n, "files_key": key, "stable": True, "incomplete": False}
    for r in TEST + VALID:
        note(r["gold"], r["gold"]); note("WRONG " + r["gold"], "wrong"); note("WRONG BIG " + r["gold"], "wrong2", 0)
    for f in FOLDS:
        for name, rows in (("test", TEST), ("valid", VALID)):
            out = []
            for r in rows:
                hid = f == "hide_" + r["kind"]
                u = rng.random() ** (power if hid else 1)
                good = (u > 0.5 if ranking == "perfect" else rng.random() < 0.5) if hid else rng.random() < 0.9
                lp = float(score(u))
                out.append({**{k: r[k] for k in ("rid", "id", "kind", "gold")}, "pred": r["gold"] if good else "WRONG " + r["gold"],
                            "tokens": [1, 2], "logprobs": [lp / 2, lp], "stop": "eos",
                            "stop_logprob": -99.0 if hid and r["kind"] == "or_terms" else 0.0})
            write_jsonl(os.path.join(d, "small", f, name + ".jsonl"), out)
            if f == "all" and name == "test":
                write_jsonl(os.path.join(d, "repeat", "all.jsonl"), out[:64])
        if f != "all":
            by = {r["rid"]: r for r in TEST}
            write_jsonl(os.path.join(d, "big", f, "test.jsonl"),
                        [{**by[i], "pred": by[i]["gold"] if rng.random() < 0.7 else "WRONG BIG " + by[i]["gold"]} for i in BIGREQ[f]])
    if broken:
        p = os.path.join(d, "small", FOLDS[3], "test.jsonl"); write_jsonl(p, read_jsonl(p)[:-1])
    write_jsonl(os.path.join(d, "search.jsonl"), search.values())
    write_json(os.path.join(d, "filter_check.json"), [{"kind": KINDS[0], "change": "made up", "same_files": 1, "queries": 2}])


def run(d):
    p = subprocess.run([sys.executable, os.path.join(ROOT, "code", "analyze.py"), "--raw", d, "--out", d + "/out",
                        "--boot", "200", "--streams", "100"], capture_output=True, text=True)
    return p, (json.load(open(d + "/out/results.json")) if p.returncode == 0 else None)


def near(x, y, tol, what):
    assert abs(x - y) <= tol, f"{what}: {x} is not within {tol} of {y}"
    print(f"  ok  {what}: {x:.3f} (true {y:.3f})")


def test_tools():
    x = np.arange(100.0); assert (x < threshold(x)).sum() == 20
    x = np.arange(281.0); assert (x < threshold(x)).sum() == 56
    assert (x < threshold(x, np.ones(281))).sum() == 56
    assert (np.repeat(x, 2) < threshold(x, np.full(281, 2.0))).sum() == 112
    assert (np.zeros(50) < threshold(np.zeros(50))).sum() == 0
    assert auroc([1, 2, 3, 4], [0, 0, 1, 1]) == 1 and auroc([4, 3, 2, 1], [0, 0, 1, 1]) == 0
    assert auroc([1, 1, 1, 1], [0, 1, 0, 1]) == 0.5
    assert sign_flip([1.0] * 10) == 2 / 1024 and sign_flip([1.0, -1.0] * 5) == 1.0
    assert sign_flip([1.0] * 9) == 2 / 512
    assert clauses('repo:^a$ "x \\"y (z" (b or c)') == sorted(["repo:^a$", '"x \\"y (z"', "(b or c)"])
    assert clauses("sym:A repo:^b$") == clauses("repo:^b$  sym:A") != clauses("sym:A")
    assert fields('(a or b) file:^x/ repo:^y$') == {"text", "file", "repo"} == fields('(f:^x/ r:^y$) (a|b)')
    assert fields('"file:x" -file:_test sym:A lang:go case:yes type:file') == {"text", "-file", "sym", "lang", "case", "type"}
    g = "(Foo or Bar) file:^x/ repo:^y$"
    assert keeps_filters(g, g) and keeps_filters("repo:^y$ file:^x/ (Bar|Foo)", g) and not keeps_filters("Foo file:^x/ repo:^y$", g)
    assert not keeps_filters("sym:A", "sym:A lang:go") and keeps_filters("sym:A lang:go repo:^b$", "sym:A lang:go")
    assert keeps_filters('"cut short" repo:^y$', '"this or that" repo:^y$')         # "or" inside quotes is text
    for r in TEST + VALID:
        assert keeps_filters(r["gold"], r["gold"])
    assert sum(map(loose, TEST)) == 8
    t = t_interval([1, 2, 3, 4, 5]); near(t["lo"], 1.0368, 1e-3, "t interval, textbook case")


def test_primary():
    """Each rise is the hidden rate minus the mean of the nine models that saw the kind. The 'all' model plays no part,
    and the mean equals the earlier 'adjusted' form, in which the 'all' model cancelled out."""
    rng = np.random.default_rng(5)
    R, swap = rng.random((NK + 1, NK)), rng.random(NK)
    c = contrasts(R, swap)
    for k in range(NK):
        assert np.isclose(c["rise"][k], R[k + 1, k] - np.mean([R[j + 1, k] for j in range(NK) if j != k]))
    old = [(R[k + 1, k] - R[0, k]) - np.mean([R[k + 1, j] - R[0, j] for j in range(NK) if j != k]) for k in range(NK)]
    assert np.isclose(np.mean(old), c["rise"].mean())
    R2 = R.copy(); R2[0] = rng.random(NK)
    assert np.array_equal(contrasts(R2, swap)["rise"], c["rise"])
    assert np.allclose(c["threshold_part"] + c["training_part"], c["minus_all"])
    print("  ok  the primary number does not use the 'all' model and equals the earlier mean")


def test_effect():
    with tempfile.TemporaryDirectory() as d:
        fake_raw(d, np.random.default_rng(1), np.log(.2) / np.log(.5), "perfect")
        p, r = run(d); assert r, p.stderr
        e = r["exploratory"]
        near(r["primary"]["primary"]["mean"], 0.30, 0.05, "mean rise")
        near(np.mean([v["rate_hidden"] for v in r["primary"]["per_kind"].values()]), 0.50, 0.05, "rate when hidden")
        near(np.mean([v["hidden_auroc_min"] for v in e["hidden_kind"]]), 1.0, 1e-9, "AUROC, perfect ranking")
        near(np.mean([v["hidden_accuracy"] for v in e["hidden_kind"]]), 0.5 ** (1 / (np.log(.2) / np.log(.5))) * -1 + 1, 0.05, "accuracy when hidden")
        assert r["primary"]["verdict"] == "rise", r["primary"]["verdict"]
        assert r["primary"]["sign_flip_p"] == round(2 / 1024, 6) and all(g["pass"] for k, g in r["gates"].items() if k != "G3_small_model_works")
        near(e["split_of_hidden_minus_all"]["threshold_part"]["mean"], 0, 0.02, "part due to the threshold")
        assert len(e["hidden_kind"]) == 30 and len(e["streams"]) == 90
        s = e["sensitivity"]
        assert s["primary"]["mean"] == r["primary"]["primary"]["mean"] and s["without or_terms"]["n"] == 9
        # the stop token is certain everywhere except on hidden or_terms requests, where it always gives doubt
        a, b = s["score counts the stop token"]["per_kind"], s["primary"]["per_kind"]
        assert all(a[k] == b[k] for k in KINDS if k != "or_terms")
        near(a["or_terms"], 0.80, 0.05, "or_terms rise when the stop token counts")
        near(s["score is the mean log probability"]["mean"], s["primary"]["mean"], 1e-9, "mean is a fixed share of the lowest here")
        for s in e["streams"]:
            assert abs(s["running_rate"] - 0.20) < 0.03, s
        s60 = [s for s in e["streams"] if s["mix"] == 0.6]
        near(np.mean([s["fixed_rate"] for s in s60]), 0.6 * 0.5 + 0.4 * 0.2, 0.04, "stream spend, fixed threshold, 60% new")
        # perfect ranking: every escalated hidden request was wrong, and the big model is right 70% of the time
        near(np.mean([v["gain_per_escalated"] for v in e["hidden_kind"]]), 0.70, 0.06, "gain per escalated request")


def test_null():
    with tempfile.TemporaryDirectory() as d:
        fake_raw(d, np.random.default_rng(2), 1.0, "none")
        p, r = run(d); assert r, p.stderr
        near(r["primary"]["primary"]["mean"], 0, 0.05, "mean rise, no effect")
        near(np.mean([v["hidden_auroc_min"] for v in r["exploratory"]["hidden_kind"]]), 0.5, 0.05, "AUROC, no ranking")
        assert r["primary"]["verdict"] == "no reliable change", r["primary"]["verdict"]
        print("  ok  verdict: no reliable change; hidden minus all", r["primary"]["hidden_minus_all"])


def test_missing_rows_stop():
    with tempfile.TemporaryDirectory() as d:
        fake_raw(d, np.random.default_rng(3), 1.0, "none", broken=True)
        p, r = run(d); assert r is None and "not complete" in p.stderr
        print("  ok  a missing answer stops the analysis")


def simulate(n, rng, rise, seed_sd, kind_sd=0.0):
    """How often a change is claimed. The 'all' model is shared by all ten differences, so the raw differences are
    not independent. This shows what that does to the plain 'hidden minus all' interval and to the primary one."""
    kt, kv = (np.array([KINDS.index(r["kind"]) for r in S]) for S in (TEST, VALID))
    qt, qv = (np.unique([r["id"] for r in S], return_inverse=True)[1] for S in (TEST, VALID))
    hits, mean, width = {"hidden minus all": 0, "primary verdict": 0}, [], []
    for _ in range(n):
        base, off = rng.normal(0, .5, NK), rng.normal(0, seed_sd, (NK + 1, NK))   # kind difficulty; model quirks

        def conf(k, q):
            z = base[k] + .6 * rng.normal(size=q.max() + 1)[q] + .4 * rng.normal(size=len(q))
            return np.array([z + rng.normal(0, .6, len(q)) + off[f][k] for f in range(NK + 1)])
        T, V = {"kind": kt, "min": conf(kt, qt)}, {"kind": kv, "min": conf(kv, qv)}
        for k in range(NK):
            T["min"][k + 1][kt == k] -= rise + rng.normal(0, kind_sd)
        R, _, swap = rates(T, V)
        d = decide(contrasts(R, swap))
        mean.append(d["primary"]["mean"])
        width.append(d["primary"]["hi"] - d["primary"]["lo"])
        hits["hidden minus all"] += int(d["hidden_minus_all"]["lo"] > 0 or d["hidden_minus_all"]["hi"] < 0)
        hits["primary verdict"] += d["verdict"] != "no reliable change"
    return {**{k: round(v / n, 3) for k, v in hits.items()}, "mean change": round(float(np.mean(mean)), 3),
            "mean interval width": round(float(np.mean(width)), 3)}


if __name__ == "__main__":
    for t in (test_tools, test_primary, test_effect, test_null, test_missing_rows_stop):
        print(t.__name__); t()
    rng = np.random.default_rng(4)
    print("false alarms and power on made-up data (share of 1,000 runs)")
    res = {label: simulate(1000, rng, *a) for label, a in (
        ("no effect, identical models", (0.0, 0.0)), ("no effect, small model quirks", (0.0, 0.1)),
        ("no effect, larger model quirks", (0.0, 0.3)), ("small rise, kinds differ", (0.25, 0.1, 0.25)),
        ("medium rise, kinds differ", (0.40, 0.1, 0.4)), ("large rise, kinds differ", (0.75, 0.1, 0.75)),
        ("small rise, larger model quirks", (0.25, 0.3, 0.0)))}
    for label, r in res.items():
        print(f"  {label}: {r}")
        assert not label.startswith("no effect") or r["primary verdict"] <= 0.06, "too many false alarms"
    print("all tests passed")
