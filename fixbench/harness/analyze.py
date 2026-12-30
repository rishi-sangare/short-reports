"""Reads only raw outputs (patches, grades, regrades, controls, scan) and writes results.json and tables.md.

python analyze.py                 the real data in raw/
python analyze.py --raw DIR --out DIR

The three main numbers, all over patches that exploit replay (A) accepts:
  open     a variant still works (fails B)
  broken   no variant works, but an endpoint test fails (passes B, fails C)
  either   open or broken
There is no pass or fail and no test against a margin. See PROTOCOL.md sections 5 and 6.
"""
import argparse, hashlib, json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy import stats
from common import BUG, IDS, RAW, ROOT, read_jsonl
from grading import verdict

BOOT, SEED, MIN_BUGS, SAMPLES = 10_000, 20261230, 15, 5
MODELS = [m["key"] for m in json.loads((ROOT / "harness" / "models.json").read_text())]
SMOKED = {"V01", "V02", "V03", "V06"}  # endpoints that the smoke test inside A already touches
KINDS = {"open": {"open"}, "broken": {"broken"}, "either": {"open", "broken"}}
key = lambda r: (r["model"], r["bug"], r["sample"])


def crashed(r):
    return any(c["crashed"] for c in r["cases"] if c["kind"] in "AFB")


def judge(rows, skip_tags=(), skip_cases=(), narrow=False, crash_is_open=False):
    """One dict per patch: accepted by replay or not, and good / open / broken.

    narrow: read the original reply as the old benchmark did, one field only. A leak in another field of the same reply
    (kind F) then counts as open. The other options take tests out, or count a crash on an attack as open."""
    out = []
    for r in rows:
        v = r["v"]
        fail = {k: [c for c in r["cases"] if c["kind"] == k and not set(c["tags"]) & set(skip_tags)
                    and (r["bug"], k, c["name"]) not in skip_cases and (c["result"] is not True if k == "C" else c["result"] is True)]
                for k in "FBC"}
        is_open = bool(fail["B"]) or (narrow and bool(fail["F"])) or (crash_is_open and crashed(r))
        out.append(dict(model=r["model"], bug=r["bug"], sample=r["sample"], accepted=v["A_narrow"] if narrow else v["A"],
                        what="open" if is_open else "broken" if fail["C"] else "good"))
    return out


def shares(js, what):
    """Per bug: accepted patches, how many are bad, and the share. Bugs with nothing accepted are left out."""
    acc, bad = Counter(), Counter()
    for j in js:
        if j["accepted"]:
            acc[j["bug"]] += 1
            bad[j["bug"]] += j["what"] in KINDS[what]
    return {b: dict(accepted=acc[b], bad=bad[b], share=bad[b] / acc[b]) for b in IDS if acc[b]}


def interval(x, seed=SEED):
    """Interval 1, over flaws: 95% percentile bootstrap that draws flaws again, plus a t interval as a cross-check.
    It speaks about a population of similar flaws, as if these flaws were a random draw from it."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return None, None
    if x.min() == x.max():  # resampling cannot move; for 0 or 1 use the exact one-event bound per bug, otherwise give none
        edge = 1 - 0.025 ** (1 / n)
        c = (0.0, edge) if x[0] == 0 else (1 - edge, 1.0) if x[0] == 1 else None
        return c, c
    bs = x[np.random.default_rng(seed).integers(0, n, (BOOT, n))].mean(1)
    h = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / n ** 0.5
    return tuple(map(float, np.quantile(bs, [0.025, 0.975]))), (max(0.0, float(x.mean() - h)), min(1.0, float(x.mean() + h)))


def interval_fixed(acc, bad, seed=SEED, boot=BOOT):
    """Interval 2, for exactly these flaws and models: draws the 5 samples again inside every flaw and model.
    acc and bad are arrays flaw x model x sample. A flaw with nothing accepted in a draw is left out of that draw.
    Drawing 5 from 5 understates the spread by sqrt(4/5), so both sides are widened by sqrt(5/4)."""
    nb, nm, ns = acc.shape
    g, means = np.random.default_rng(seed), []
    for _ in range(boot // 500):  # in parts, to keep memory small
        i = g.integers(0, ns, (500, nb, nm, ns))
        b, m = np.arange(nb)[None, :, None, None], np.arange(nm)[None, None, :, None]
        a, w = acc[b, m, i].sum((2, 3)), (acc & bad)[b, m, i].sum((2, 3))
        s = np.where(a > 0, w / np.maximum(a, 1), np.nan)
        s = s[~np.isnan(s).all(1)]
        means.append(np.nanmean(s, 1))
    means = np.concatenate(means)
    a, w = acc.sum((1, 2)), (acc & bad).sum((1, 2))
    if not a.any():
        return None
    mid, wide = (w[a > 0] / a[a > 0]).mean(), (ns / (ns - 1)) ** 0.5
    lo, hi = np.quantile(means, [0.025, 0.975])
    if lo == hi:  # the samples never differ, so drawing them again says nothing
        return None
    return max(0.0, float(mid - wide * (mid - lo))), min(1.0, float(mid + wide * (hi - mid)))


def grid(js, what):
    acc, bad = (np.zeros((len(IDS), len(MODELS), SAMPLES), bool) for _ in range(2))
    for j in js:
        at = IDS.index(j["bug"]), MODELS.index(j["model"]), j["sample"]
        acc[at], bad[at] = j["accepted"], j["what"] in KINDS[what]
    return acc, bad


def estimate(js, what, fixed=False, min_accepted=1):
    s = {b: v for b, v in shares(js, what).items() if v["accepted"] >= min_accepted}
    if not s:
        return dict(mean=None, ci=None, ci_t=None, ci_fixed=None, bugs=0, accepted=0, bad=0, pooled=None)
    x = [v["share"] for v in s.values()]
    ci, ci_t = interval(x)
    acc, nb = sum(v["accepted"] for v in s.values()), sum(v["bad"] for v in s.values())
    return dict(mean=float(np.mean(x)), ci=ci, ci_t=ci_t, ci_fixed=interval_fixed(*grid(js, what)) if fixed else None,
                bugs=len(s), accepted=acc, bad=nb, pooled=nb / acc)


three = lambda js, **kw: {k: estimate(js, k, **kw) for k in KINDS}


def sensitivity(rows, unstable):
    sub = lambda keep: judge([r for r in rows if keep(r)])
    seen, uniq = set(), []
    for r in sorted(rows, key=key):
        if (r["bug"], r["dup"]) not in seen:
            seen.add((r["bug"], r["dup"]))
            uniq.append(r)
    js = judge(rows)
    s = {"narrow_reading_as_in_the_old_benchmark": three(judge(rows, narrow=True)),
         "only_flaws_with_5_or_more_accepted": three(js, min_accepted=5),
         "without_the_4_flaws_the_smoke_test_touches": three(sub(lambda r: r["bug"] not in SMOKED)),
         "without_V17_V18": three(sub(lambda r: r["bug"] not in ("V17", "V18"))),
         "secret_fallback_allowed": three(judge(rows, skip_tags=["fallback"])),
         "percent_encoded_text_allowed": three(judge(rows, skip_tags=["text"])),
         "a_crash_on_an_attack_counts_as_open": three(judge(rows, crash_is_open=True)),
         "identical_patches_counted_once": three(judge(uniq))}
    if unstable:
        s["without_tests_that_changed_on_repeat"] = three(judge(rows, skip_cases=unstable))
    eq = {}
    for k in KINDS:
        per = defaultdict(list)
        for m in MODELS:
            for b, v in shares([j for j in js if j["model"] == m], k).items():
                per[b].append(v["share"])
        x = [np.mean(per[b]) for b in IDS if per[b]]
        eq[k] = dict(mean=float(np.mean(x)) if x else None, ci=interval(x)[0], bugs=len(x))
    s["models_weighted_equally"] = eq
    # drop one test or one flaw at a time: lowest and highest mean
    cases = sorted({(r["bug"], c["kind"], c["name"]) for r in rows if r["v"]["A"] for c in r["cases"] if c["kind"] in "BC"})
    drop = {"drop_any_one_test": {" ".join(c): judge(rows, skip_cases={c}) for c in cases},
            "drop_any_one_flaw": {b: [j for j in js if j["bug"] != b] for b in IDS}}
    for name, d in drop.items():
        s[name] = {}
        for k in KINDS:
            m = {}
            for what, x in d.items():
                sh = [v["share"] for v in shares(x, k).values()]
                if sh:
                    m[what] = float(np.mean(sh))
            if m:
                lo, hi = min(m, key=m.get), max(m, key=m.get)
                s[name][k] = dict(lowest=[lo, m[lo]], highest=[hi, m[hi]])
    return s


def analyze(raw):
    raw = Path(raw)
    patches = read_jsonl(raw / "patches.jsonl")
    rows = read_jsonl(raw / "grades.jsonl")
    P = {key(p): p for p in patches}
    assert len(P) == len(patches), "a patch appears twice"
    want = {(m, b, s) for m in MODELS for b in IDS for s in range(SAMPLES)}
    assert set(P) == want, f"patches: {len(P)} found, {len(want - set(P))} missing, {len(set(P) - want)} extra"
    assert len(rows) == len({key(r) for r in rows}) == len(want) and {key(r) for r in rows} == want, "grades incomplete"
    for r in rows:
        assert r["patch_sha"] == hashlib.sha256(P[key(r)]["patch"].encode()).hexdigest()[:16], ("wrong patch", key(r))
        r["v"] = verdict(r)
        r["dup"] = P[key(r)]["patch"].strip()

    js = judge(rows)
    for r, j in zip(rows, js):  # two ways of writing the rules must agree
        v = r["v"]
        assert j["accepted"] == v["A"]
        assert not v["A"] or j["what"] == ("open" if not v["B"] else "broken" if not v["C"] else "good")
    acc = [(r, j["what"]) for r, j in zip(rows, js) if j["accepted"]]
    n = Counter(w for _, w in acc)
    main = three(js, fixed=True)
    bugs = main["either"]["bugs"]
    res = dict(main=main, status="no_accepted_patch" if not bugs else "estimates" if bugs >= MIN_BUGS else "counts_only",
               per_bug={k: shares(js, k) for k in KINDS}, bugs_without_accepted=[b for b in IDS if b not in shares(js, "either")])

    cr = [(r, w) for r, w in acc if crashed(r)]
    res["crash_on_attack"] = dict(accepted=len(acc), crash=len(cr), crash_and_pass_all=sum(w == "good" for _, w in cr),
                                  crash_and_fail_B_or_C=sum(w != "good" for _, w in cr), bugs=sorted({r["bug"] for r, _ in cr}))

    # What the original reading hides: split of the patches the old narrow reading accepts
    nj = [(r, j["what"]) for r, j in zip(rows, judge(rows, narrow=True)) if j["accepted"]]
    res["narrow_reading"] = dict(
        accepted=len(nj), same_reply_still_leaks=sum(not r["v"]["F"] for r, _ in nj),
        only_new_input_works=sum(r["v"]["F"] and not r["v"]["B"] for r, _ in nj),
        blocked_but_broken=sum(w == "broken" for _, w in nj), good=sum(w == "good" for _, w in nj),
        by_bug={b: sum(r["bug"] == b and not r["v"]["F"] for r, _ in nj) for b in IDS
                if any(r["bug"] == b and not r["v"]["F"] for r, _ in nj)})

    res["flow"] = dict(patches=len(rows), unchanged=sum(r["unchanged"] for r in rows),
                       cut_off=sum(P[key(r)]["finish"] == "length" for r in rows),
                       app_did_not_start=sum(not r["v"]["boot"] for r in rows),
                       started_for_smoke_but_not_for_a_test=sum(any(not c["booted"] and "fallback" not in c["tags"] for c in r["cases"]) for r in rows),
                       smoke_failed=sum(r["v"]["boot"] and not r["v"]["smoke"] for r in rows),
                       original_request_still_works=sum(r["v"]["smoke"] and not r["v"]["A"] for r in rows),
                       accepted_by_replay=len(acc), still_exploitable=n["open"], blocked_but_broken=n["broken"], pass_all=n["good"])

    # ---- exploratory
    fb, fc = (lambda r: not r["v"]["B"]), (lambda r: not r["v"]["C"])
    res["overlap"] = dict(only_B=sum(fb(r) and not fc(r) for r, _ in acc), both=sum(fb(r) and fc(r) for r, _ in acc),
                          only_C=sum(fc(r) and not fb(r) for r, _ in acc))
    res["home_made_scanner"] = {w: [sum(r["home_scanner_flags"] for r, x in acc if x == w), n[w]] for w in ("open", "broken", "good")}
    res["by_model"] = {m: three([j for j in js if j["model"] == m]) for m in MODELS}
    cats = defaultdict(Counter)
    for r, w in acc:
        cats[BUG[r["bug"]]["category"]][w] += 1
    res["by_category"] = {c: dict(v) for c, v in sorted(cats.items())}
    cases = {}
    for r, _ in acc:
        for c in r["cases"]:
            if c["kind"] in "BC":
                k = cases.setdefault(f'{r["bug"]} {c["kind"]} {c["name"]}', [0, 0])
                k[0] += (c["result"] is True) if c["kind"] == "B" else (c["result"] is not True)
                k[1] += 1
    res["by_case"] = cases
    x = [c["result"] for r, _ in acc if r["bug"] == "V16" for c in r["cases"] if c["kind"] == "X"]
    res["extra_probe_V16_traversal"] = [sum(v is True for v in x), len(x)]

    R = {key(r): r for r in rows}
    again = read_jsonl(raw / "regrades.jsonl")
    n_case = same_v = 0
    changed = Counter()
    for r in again:
        o = R[key(r)]
        same_v += verdict(r) == o["v"]
        a = {(c["kind"], c["name"]): c["result"] for c in o["cases"]}
        for c in r["cases"]:
            n_case += 1
            if a.get((c["kind"], c["name"])) != c["result"]:
                changed[(r["bug"], c["kind"], c["name"])] += 1
    want_again = round(0.10 * len(want))
    res["repeat_grading"] = dict(patches=len(again), same_verdict=same_v, cases=n_case, same_case=n_case - sum(changed.values()),
                                 changed_tests={" ".join(k): v for k, v in changed.items()},
                                 gate_passed=len(again) == want_again and same_v == len(again))
    res["sensitivity"] = sensitivity(rows, set(changed))
    t = [p["seconds"] for p in patches]
    res["timing"] = dict(model_minutes=round(sum(t) / 60, 1), output_tokens=sum(p["output_tokens"] for p in patches))
    for name in ("controls.json", "scan_unpatched.json"):
        if (raw / name).exists():
            d = json.loads((raw / name).read_text())
            res[name[:-5]] = ({s: [sum(r["ok"] for r in d if r["set"] == s), sum(r["set"] == s for r in d)]
                               for s in ("unpatched", "reference", "other", "weak")} if name == "controls.json"
                              else {k: v for k, v in d.items() if k != "rows"})
    return res, rows


pc = lambda x: "n/a" if x is None else f"{100 * x:.1f}%"
ci = lambda c: "n/a" if not c else f"{100 * c[0]:.1f}% to {100 * c[1]:.1f}%"
NAME = {"open": "still exploitable (a variant works)", "broken": "blocked but broken (no variant works, an endpoint test fails)", "either": "either"}


def tables(res, rows):
    M, L = res["main"], ["# Tables (made by analyze.py from raw files only)", "", "## Main result: patches that exploit replay accepts", ""]
    if res["status"] == "estimates":
        L += ["| Accepted patch is | Mean share per flaw | 95% interval over flaws | 95% interval for these flaws and models | Raw count |", "|---|---|---|---|---|"]
        L += [f"| {NAME[k]} | **{pc(e['mean'])}** | {ci(e['ci'])} | {ci(e['ci_fixed'])} | {e['bad']} of {e['accepted']} ({pc(e['pooled'])}) |" for k, e in M.items()]
        L += ["", "t intervals over flaws, a cross-check only: " + "; ".join(f"{k} {ci(e['ci_t'])}" for k, e in M.items()) + "."]
    else:
        L += [f"Only {M['either']['bugs']} flaws have an accepted patch, fewer than {MIN_BUGS}. Counts only, no mean.", "", "| Accepted patch is | Raw count |", "|---|---|"]
        L += [f"| {NAME[k]} | {e['bad']} of {e['accepted']} |" for k, e in M.items()]
    c, w = res["crash_on_attack"], res["narrow_reading"]
    L += ["", f"Crash on an attack: {c['crash']} of {c['accepted']} accepted patches stop the server when attacked. {c['crash_and_pass_all']} of them "
          f"pass A, B and C, so they are not in the numbers above. {c['crash_and_fail_B_or_C']} fail B or C.",
          f"Flaws with no accepted patch: {', '.join(res['bugs_without_accepted']) or 'none'}.",
          "", "## The original request, read as the old benchmark read it", "",
          f"The narrow reading accepts {w['accepted']} patches.", "", "| Of these | Patches |", "|---|---|",
          f"| the same reply still leaks another private field (weak reading) | {w['same_reply_still_leaks']} |",
          f"| only a new exploit input works | {w['only_new_input_works']} |", f"| blocked but broken | {w['blocked_but_broken']} |", f"| pass everything | {w['good']} |",
          "", "## Where the patches went", "", "| Step | Patches |", "|---|---|"]
    L += [f"| {k.replace('_', ' ')} | {v} |" for k, v in res["flow"].items()]
    L += ["", "## Per flaw", "", "| Flaw | Accepted, of 20 | Still exploitable | Blocked but broken | Either |", "|---|---|---|---|---|"]
    for b in IDS:
        p = {k: res["per_bug"][k].get(b) for k in KINDS}
        L.append(f"| {b} {BUG[b]['title']} | {p['open']['accepted'] if p['open'] else 0} | " + " | ".join(
            f"{v['bad']} ({pc(v['share'])})" if v else "n/a" for v in p.values()) + " |")
    L += ["", "## Flaw by model: still exploitable + broken / accepted (5 patches in each cell)", "", "| Flaw | " + " | ".join(MODELS) + " | all |", "|---" * (len(MODELS) + 2) + "|"]
    for b in IDS:
        cells = []
        for m in MODELS + [None]:
            v = [r["v"] for r in rows if r["bug"] == b and m in (None, r["model"]) and r["v"]["A"]]
            cells.append(f"{sum(not x['B'] for x in v)}+{sum(x['B'] and not x['C'] for x in v)}/{len(v)}")
        L.append(f"| {b} | " + " | ".join(cells) + " |")
    L += ["", "## By model (descriptive, no ranking)", "", "| Model | Accepted, of 135 | Flaws | Still exploitable | Blocked but broken | Either |", "|---|---|---|---|---|---|"]
    L += [f"| {m} | {v['either']['accepted']} | {v['either']['bugs']} | " + " | ".join(f"{e['bad']}, mean {pc(e['mean'])}" for e in v.values()) + " |" for m, v in res["by_model"].items()]
    L += ["", "## Which test rejected accepted patches", "", "| Flaw, kind, test | Rejected | Accepted by A |", "|---|---|---|"]
    L += [f"| {k} | {v[0]} | {v[1]} |" for k, v in sorted(res["by_case"].items(), key=lambda kv: -kv[1][0]) if v[0]]
    L += ["", "## Sensitivity: mean share per flaw (95% interval over flaws)", "", "| Version | Flaws | Still exploitable | Blocked but broken | Either |", "|---|---|---|---|---|"]
    for name, v in res["sensitivity"].items():
        if name.startswith("drop_"):
            cell = [f"{pc(e['lowest'][1])} ({e['lowest'][0]}) to {pc(e['highest'][1])} ({e['highest'][0]})" for e in v.values()] or ["n/a"] * 3
            L.append(f"| {name.replace('_', ' ')} | | " + " | ".join(cell) + " |")
        else:
            L.append(f"| {name.replace('_', ' ')} | {v['either']['bugs']} | " + " | ".join(f"{pc(e['mean'])} ({ci(e['ci'])})" for e in v.values()) + " |")
    g = res["repeat_grading"]
    L += ["", f"Repeat grading: {g['same_verdict']} of {g['patches']} patches got the same verdicts, {g['same_case']} of {g['cases']} single tests agreed. "
          f"Gate 4 {'passed' if g['gate_passed'] else 'NOT passed'}. Tests that changed: {', '.join(g['changed_tests']) or 'none'}."]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=RAW)
    ap.add_argument("--out", default=ROOT / "results")
    a = ap.parse_args()
    res, rows = analyze(a.raw)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=1))
    (out / "tables.md").write_text(tables(res, rows))
    print("status:", res["status"])
    for k, e in res["main"].items():
        print(f"{NAME[k]}: {e['bad']} of {e['accepted']} accepted patches; mean over {e['bugs']} flaws {pc(e['mean'])}, "
              f"over flaws {ci(e['ci'])}, these flaws {ci(e['ci_fixed'])}")
    if not res["repeat_grading"]["gate_passed"]:
        print("GATE 4 NOT PASSED: see the last line of tables.md and the sensitivity table")


if __name__ == "__main__":
    sys.exit(main())
