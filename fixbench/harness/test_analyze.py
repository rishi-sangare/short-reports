"""Checks analyze.py on made-up data with known answers.   python test_analyze.py"""
import hashlib, json, tempfile
from pathlib import Path
import numpy as np
from analyze import MODELS, analyze, tables
from checks import cases_for
from common import IDS


def make(outcome, drop=0, regrade_flip=False):
    """outcome(model, bug, sample) -> the wanted verdicts, for example dict(A=False), dict(B=False, tag="fallback"),
    dict(F=False) or dict(crash=True). Writes raw files, returns the folder."""
    d, P, G = Path(tempfile.mkdtemp()), [], []
    for m in MODELS:
        for b in IDS:
            for s in range(5):
                o = {"boot": True, "tag": None, "crash": False, **outcome(m, b, s)}
                patch = o.get("patch", f"// {m} {b} {s}\n")
                P.append(dict(model=m, bug=b, sample=s, patch=patch, finish="stop", seconds=1.0, output_tokens=10))
                cs, hit = [], set()
                for c in cases_for(b):  # the first fitting case of a kind fails, the others pass
                    k = c["kind"]
                    fail = not o.get(k, True) and k not in hit and (o["tag"] is None or o["tag"] in c["tags"])
                    if fail:
                        hit.add(k)
                    cs.append(dict(kind=k, name=c["name"], tags=c["tags"], result=(not fail if k == "C" else fail),
                                   booted=True, crashed=o["crash"] and k == "A", tries=1, evidence=""))
                G.append(dict(model=m, bug=b, sample=s, smoke=dict(result=o["boot"] or None, booted=o["boot"], evidence=""),
                              cases=cs if o["boot"] else [], unchanged=False, home_scanner_flags=False,
                              patch_sha=hashlib.sha256(patch.encode()).hexdigest()[:16]))
    (d / "patches.jsonl").write_text("".join(json.dumps(p) + "\n" for p in P[drop:]))
    (d / "grades.jsonl").write_text("".join(json.dumps(g) + "\n" for g in G))
    R = json.loads(json.dumps(G[:54]))
    if regrade_flip:
        R[0]["cases"][-1]["result"] = not R[0]["cases"][-1]["result"]
    (d / "regrades.jsonl").write_text("".join(json.dumps(g) + "\n" for g in R))
    return d


near = lambda a, b: abs(a - b) < 1e-12


def test_known_answer():
    """V01: 20 accepted, 5 open. V02: 10 accepted, all broken. V03: none accepted. V04: never starts.
    V05: 20 accepted, 10 fail B and C, which counts as open only. The others are clean."""
    def o(m, b, s):
        i = MODELS.index(m)
        return {"V01": dict(B=i != 0), "V02": dict(A=i < 2, C=False), "V03": dict(A=False, B=False),
                "V04": dict(boot=False), "V05": dict(B=i > 1, C=i > 1)}.get(b, {})
    r, rows = analyze(make(o))
    op, br, ei = (r["main"][k] for k in ("open", "broken", "either"))
    assert r["status"] == "estimates" and op["bugs"] == 25 and op["accepted"] == 20 + 10 + 23 * 20
    assert (op["bad"], br["bad"], ei["bad"]) == (15, 10, 25)
    assert near(op["mean"], (0.25 + 0.5) / 25) and near(br["mean"], 1 / 25) and near(ei["mean"], 1.75 / 25)
    assert near(ei["pooled"], 25 / 490) and near(op["mean"] + br["mean"], ei["mean"])
    assert r["bugs_without_accepted"] == ["V03", "V04"] and r["flow"]["app_did_not_start"] == 20
    assert r["flow"]["original_request_still_works"] == 30 and r["flow"]["pass_all"] == 465
    assert r["overlap"] == dict(only_B=5, both=10, only_C=10)
    assert r["by_model"][MODELS[0]]["either"]["bad"] == 15 and r["by_model"][MODELS[3]]["either"]["bad"] == 0
    s = r["sensitivity"]
    assert s["drop_any_one_flaw"]["broken"]["lowest"] == ["V02", 0] and near(s["drop_any_one_flaw"]["open"]["lowest"][1], 0.25 / 24)
    assert near(s["without_the_4_flaws_the_smoke_test_touches"]["either"]["mean"], 0.5 / 22)  # V03 had nothing accepted anyway
    g = r["repeat_grading"]
    assert g["gate_passed"] and g["patches"] == g["same_verdict"] == 54 and g["cases"] == g["same_case"] and not g["changed_tests"]
    t = tables(r, rows)
    assert "| V01 | 5+0/5 | 0+0/5 | 0+0/5 | 0+0/5 | 5+0/20 |" in t and "| 20 | 5 (25.0%) | 0 (0.0%) | 5 (25.0%) |" in t
    # interval over flaws: a bootstrap written a second way
    x, g = [0.25, 0.5] + [0.0] * 23, np.random.default_rng(1)
    bs = [np.mean(g.choice(x, 25)) for _ in range(20000)]
    assert np.allclose(op["ci"], np.quantile(bs, [0.025, 0.975]), atol=0.006), op["ci"]


def test_fixed_interval():
    """Second way: a slow loop over flaws and models, on made-up patches that differ inside the cells."""
    def o(m, b, s):
        return dict(A=(IDS.index(b) + s) % 3 != 0, B=(IDS.index(b) * MODELS.index(m) + s) % 4 != 0)
    d = make(o)
    e = analyze(d)[0]["main"]["open"]
    g, means = np.random.default_rng(5), []
    for _ in range(3000):
        sh = []
        for b in IDS:
            a = w = 0
            for m in MODELS:
                for s in g.integers(0, 5, 5):
                    v = o(m, b, s)
                    a += v["A"]
                    w += v["A"] and not v["B"]
            if a:
                sh.append(w / a)
        means.append(np.mean(sh))
    lo, hi = np.quantile(means, [0.025, 0.975])
    want = [e["mean"] - 1.25 ** 0.5 * (e["mean"] - lo), e["mean"] + 1.25 ** 0.5 * (hi - e["mean"])]
    assert np.allclose(e["ci_fixed"], want, atol=0.006), (e["ci_fixed"], want)


def test_no_effect():
    m = analyze(make(lambda m, b, s: {}))[0]["main"]["either"]
    assert m["mean"] == 0 and m["bad"] == 0 and m["ci"][0] == 0 and 0.12 < m["ci"][1] < 0.13 and m["ci_fixed"] is None


def test_large_effect():
    r, rows = analyze(make(lambda m, b, s: dict(B=(IDS.index(b) + s) % 2 == 0)))
    assert 0.45 < r["main"]["open"]["mean"] < 0.55 and r["main"]["broken"]["bad"] == 0
    assert "margin" not in json.dumps(r) and "margin" not in tables(r, rows)


def test_nothing_accepted():
    r, rows = analyze(make(lambda m, b, s: dict(A=False)))
    assert r["main"]["either"]["mean"] is None and r["status"] == "no_accepted_patch" and len(r["bugs_without_accepted"]) == 27
    tables(r, rows)


def test_too_few_flaws():
    r, rows = analyze(make(lambda m, b, s: dict(A=IDS.index(b) < 14, B=False)))
    assert r["main"]["open"]["bugs"] == 14 and r["status"] == "counts_only"
    head = tables(r, rows).split("## Per flaw")[0]
    assert "Counts only" in head and "Mean share" not in head


def test_narrow_reading():
    """V12 to V14: the reply still leaks another field. Not accepted by the full reading, open under the narrow one."""
    r, _ = analyze(make(lambda m, b, s: dict(F=False) if b in ("V12", "V13", "V14") else dict(B=False) if b == "V01" else {}))
    assert r["main"]["open"]["bugs"] == 24 and near(r["main"]["open"]["mean"], 1 / 24)
    n = r["sensitivity"]["narrow_reading_as_in_the_old_benchmark"]["open"]
    assert n["bugs"] == 27 and near(n["mean"], 4 / 27)
    w = r["narrow_reading"]
    assert (w["accepted"], w["same_reply_still_leaks"], w["only_new_input_works"], w["good"]) == (540, 60, 20, 460)
    assert w["by_bug"] == {"V12": 20, "V13": 20, "V14": 20}


def test_crash_and_small_counts():
    """V10: 20 patches crash on the attack and pass everything. V11: crash and broken. V20: only 2 accepted, both open."""
    def o(m, b, s):
        return {"V10": dict(crash=True), "V11": dict(crash=True, C=False),
                "V20": dict(A=m == MODELS[0] and s < 2, B=False)}.get(b, {})
    r, _ = analyze(make(o))
    c = r["crash_on_attack"]
    assert (c["crash"], c["crash_and_pass_all"], c["crash_and_fail_B_or_C"], c["bugs"]) == (40, 20, 20, ["V10", "V11"])
    assert near(r["main"]["open"]["mean"], 1 / 27)
    assert near(r["sensitivity"]["a_crash_on_an_attack_counts_as_open"]["open"]["mean"], 3 / 27)
    five = r["sensitivity"]["only_flaws_with_5_or_more_accepted"]["open"]
    assert five["bugs"] == 26 and five["mean"] == 0


def test_tags_and_copies():
    """Only the fallback variant fails for V17 and V18, only the text tests for V05, V06 and V07. V21: 20 copies, V22: 19 equal bad ones."""
    def o(m, b, s):
        first = m == MODELS[0] and s == 0
        return (dict(B=False, tag="fallback") if b in ("V17", "V18") else dict(C=False, tag="text") if b in ("V05", "V06", "V07")
                else dict(patch="same\n", B=False) if b == "V21" else dict(patch="x\n" if first else "y\n", B=first) if b == "V22" else {})
    r = analyze(make(o))[0]
    m, s = r["main"], r["sensitivity"]
    assert near(m["broken"]["mean"], 3 / 27) and near(m["open"]["mean"], (2 + 1 + 0.95) / 27)
    assert near(s["secret_fallback_allowed"]["open"]["mean"], 1.95 / 27) and s["percent_encoded_text_allowed"]["broken"]["mean"] == 0
    assert near(s["without_V17_V18"]["open"]["mean"], 1.95 / 25)
    assert near(s["identical_patches_counted_once"]["open"]["mean"], 3.5 / 27)


def test_bad_input_is_refused():
    try:
        analyze(make(lambda m, b, s: {}, drop=1))
    except AssertionError:
        pass
    else:
        raise SystemExit("missing patch was not noticed")
    r, rows = analyze(make(lambda m, b, s: {}, regrade_flip=True))
    g = r["repeat_grading"]
    assert not g["gate_passed"] and g["same_verdict"] == 53 and len(g["changed_tests"]) == 1
    assert "without_tests_that_changed_on_repeat" in r["sensitivity"] and "NOT passed" in tables(r, rows)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
