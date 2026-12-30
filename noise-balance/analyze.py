"""Reads raw files only (design/, judge/, sets/, preds/, runs/, failures/, old judge answers) and writes
results.json and tables.md. No model, no network. Usage: python analyze.py [--root DIR]

Primary: C minus B over all complete blocks (15 planned). The split into three steps uses blocks 0 to 9 only."""
import argparse
from functools import cache
from itertools import product

import numpy as np
from scipy import stats

import failures
from common import *

MARGIN = 3.0
STEPS = {"B-F": "leftover wrong labels", "C-B": "judge selection inside classes, blocks 0 to 9 only",
         "D-C": "skewed class counts", "D-F": "total"}


@cache
def sign_patterns(n): return np.array(list(product((1., -1.), repeat=n)))


def paired(d):
    d = np.asarray(d, float); n = len(d); m = d.mean(); sd = d.std(ddof=1); se = sd / np.sqrt(n)
    h = stats.t.ppf(.975, n - 1) * se
    p = float(2 * stats.t.sf(abs(m / se), n - 1)) if se > 0 else (1.0 if m == 0 else 0.0)
    flip = float((np.abs(sign_patterns(n) @ d / n) >= abs(m) - 1e-9).mean())
    return {"n": n, "mean": m, "sd": sd, "ci95": [m - h, m + h], "p_t": p, "p_signflip": flip,
            "positive": int((d > 1e-9).sum()), "negative": int((d < -1e-9).sum()), "diffs": [round(float(x), 4) for x in d]}


def verdict(r, boot):
    """The t interval decides. boot is the interval over blocks and articles; it can only add the word fragile."""
    lo, hi = r["ci95"]; clear = lo > 0 or hi < 0
    v = ("cost" if lo > 0 else "benefit" if hi < 0 else
         "none_shown_within_margin" if lo > -MARGIN and hi < MARGIN else "not_settled")
    why = []
    if (r["p_t"] < .05) != (r["p_signflip"] < .05): why.append("the t-test and the sign-flip test disagree")
    if clear and boot[0] <= 0 <= boot[1]: why.append("the interval over blocks and articles includes 0")
    null = " This does not mean that the students behave the same: see the key secondary measure."
    return {"code": v, "fragile": bool(why), "fragile_because": why,
            "text": {"cost": "Judge selection inside classes cost accuracy in this setup.",
                     "benefit": "Judge-selected articles were better training examples than random ones in this setup.",
                     "none_shown_within_margin": "No effect on accuracy shown. A mean effect of 3 points or more is not compatible with the interval." + null,
                     "not_settled": "Not settled. Report the range that is still possible." + null}[v]}


def load_runs(root, blocks, test):
    """ok[block][cond] = parsed answers over the test articles. A block with any run missing is left out and listed."""
    ok, bad, versions = {}, {}, {}
    for b in blocks:
        got, why = {}, []
        for c in conds_of(b):
            p, m = root / f"preds/b{b:02d}_{c}.jsonl", root / f"runs/b{b:02d}_{c}.json"
            if not (p.exists() and m.exists()): why.append(f"{c} missing"); continue
            rows = read_jsonl(p); meta = read_json(m); s = root / f"sets/block_{b:02d}.json"
            assert [r["row"] for r in rows] == test["rows"], f"{p.name}: wrong test articles"
            assert meta["seed"] == TRAIN_SEED + b, f"{m.name}: wrong seed"
            assert meta["n_train"] == len(read_json(s)[c]), f"{m.name}: wrong number of training examples"
            assert meta["set_sha"] == sha_file(s), f"{m.name}: trained on another version of the set file"
            versions.setdefault(json.dumps([meta["env"]["code_sha"], meta["env"]["protocol_sha"]], sort_keys=True), []).append(m.name)
            if not np.isfinite(meta["loss"][-1]["train_loss"]): why.append(f"{c} loss not finite"); continue
            got[c] = [parse(r["raw"]) for r in rows]
        if why: bad[b] = why
        else: ok[b] = got
    assert len(versions) == 1, f"runs used {len(versions)} versions of the code or the protocol: {list(versions.values())}"
    return ok, bad


def test_judge(root, test):
    """For every test article: did the judge return its label? None in the second list means unreadable."""
    a = {r["row"]: parse(r["raw"])[0] for p in (root / "judge/test").glob("part_*.jsonl") for r in read_jsonl(p)}
    assert set(a) == set(test["rows"]), "judge answers for the test articles are incomplete"
    ans = [a[i] for i in test["rows"]]
    return np.array([x == l for x, l in zip(ans, test["labels"])]), ans


def predicted_kept(root):
    """Expected kept counts per block from the judge's saved answers on the old test set and the known noise process."""
    old = read_jsonl(root / "old/judge-3b-zero-shot.jsonl"); P = np.zeros((4, 4))
    for r in old:
        lab = parse(r["raw"])[0]
        if lab: P[LABELS.index(r["gold"]), LABELS.index(lab)] += 1
    n = np.array([sum(r["gold"] == l for r in old) for l in LABELS]); P /= n[:, None]
    joint = np.full((4, 4), PER_CLASS * NOISE_RATE / 3); np.fill_diagonal(joint, PER_CLASS * (1 - NOISE_RATE))
    return (joint * P).sum(0)          # sum over true class t of N(t, given c) * P(judge c | t)


def miss_split(answers, labels):
    """Per class: articles, how many the judge returned as another class, how many answers were unreadable."""
    return {l: {"articles": sum(x == l for x in labels),
                "another_class": sum(a is not None and a != l for a, x in zip(answers, labels) if x == l),
                "unreadable": sum(a is None for a, x in zip(answers, labels) if x == l)} for l in LABELS}


def set_facts(root, b):
    d = read_json(root / f"design/block_{b:02d}.json"); s = read_json(root / f"sets/block_{b:02d}.json")
    truth = dict(zip(d["rows"], d["truth"])); given = dict(zip(d["rows"], d["given"]))
    judge = {r["row"]: parse(r["raw"])[0] for p in (root / f"judge/block_{b:02d}").glob("part_*.jsonl") for r in read_jsonl(p)}
    assert set(judge) == set(truth)
    assert {i for i in truth if judge[i] == given[i]} == {i for i, _ in s["F"]}, "F is not what the filter keeps"
    good = [i for i in truth if truth[i] == given[i]]                                    # correctly labelled articles
    f = {"n": len(s["F"]),
         "kept_by_label": [sum(l == x for _, x in s["F"]) for l in LABELS],
         "wrong": sum(truth[i] != l for i, l in s["F"]),
         "wrong_labels_before": sum(truth[i] != given[i] for i in truth),
         "correct_dropped": sum(judge[i] != truth[i] for i in good),
         "leftover_true_by_given": [[sum(truth[i] == t and l == g and t != g for i, l in s["F"]) for g in LABELS] for t in LABELS],
         "judge_recall": [sum(judge[i] == l for i in truth if truth[i] == l) / sum(truth[i] == l for i in truth) for l in LABELS],
         "not_returned_block": miss_split([judge[i] for i in truth], truth.values()),
         "not_returned_dropped_correct": miss_split([judge[i] for i in good], [truth[i] for i in good]),
         "not_returned_C": miss_split([judge[i] for i, _ in s["C"]], [l for _, l in s["C"]]),
         "error_rate": {c: sum(truth[i] != l for i, l in s[c]) / len(s[c]) for c in CONDS},
         "not_returned_share_C": sum(judge[i] != l for i, l in s["C"]) / len(s["C"]),
         "positions_changed_B_to_C": sum(x != y for x, y in zip(s["B"], s["C"]))}
    assert f["error_rate"]["B"] == f["error_rate"]["C"] == f["error_rate"]["D"] == 0
    assert [l for _, l in s["B"]] == [l for _, l in s["C"]]
    return f


def bootstrap(delta, gold, reps=10000, seed=0):
    """delta: blocks x articles, in points. Articles are drawn inside each class."""
    rng = np.random.default_rng(seed); nb = delta.shape[0]; idx = [np.flatnonzero(gold == l) for l in LABELS]
    a, both = np.empty(reps), np.empty(reps)
    for r in range(reps):
        j = np.concatenate([rng.choice(i, len(i)) for i in idx]); per = delta[:, j].mean(1)
        a[r] = per.mean(); both[r] = per[rng.integers(0, nb, nb)].mean()
    q = lambda x: [float(v) for v in np.percentile(x, [2.5, 97.5])]
    return {"articles_only": q(a), "blocks_and_articles": q(both), "reps": reps, "seed": seed}


def analyse(root, blocks):
    test = read_json(root / "design/test.json"); gold = np.array(test["labels"])
    ok, bad = load_runs(root, blocks, test); bs = sorted(ok); sp = [b for b in bs if b < N_SPLIT]
    assert len(sp) >= 2, f"only {len(sp)} complete blocks among 0 to {N_SPLIT - 1}"
    returned, ans = test_judge(root, test)
    hits = lambda c, use: np.array([[p == g for (p, _), g in zip(ok[b][c], gold)] for b in use], float)
    # all blocks, B and C
    B, C = hits("B", bs), hits("C", bs); D = 100 * (C - B); on = lambda mask: paired(D[:, mask].mean(1))
    prim = on(np.ones(len(gold), bool)); boot = bootstrap(D, gold)
    side = {"not_returned": ~returned, "returned": returned}
    level = lambda h, mask: float(100 * h[:, mask].mean())
    key = {k: {"articles": int(m.sum()), "B": level(B, m), "C": level(C, m), "C-B": on(m)} for k, m in side.items()}
    by_class = {l: {k: {"articles": int((m & (gold == l)).sum()), "C-B": on(m & (gold == l))} for k, m in side.items() if (m & (gold == l)).any()}
                for l in LABELS}
    # blocks 0 to 9, all four sets
    hit = {c: hits(c, sp) for c in CONDS}; acc = {c: 100 * hit[c].mean(1) for c in CONDS}
    rec = {c: {l: 100 * hit[c][:, gold == l].mean(1) for l in LABELS} for c in CONDS}
    diff = {k: acc[k[0]] - acc[k[2]] for k in STEPS}
    assert np.allclose(diff["B-F"] + diff["C-B"] + diff["D-C"], diff["D-F"])
    facts = {b: set_facts(root, b) for b in bs}; pred = predicted_kept(root)
    kept = np.array([facts[b]["kept_by_label"] for b in bs]); mean = lambda f: float(np.mean([f(facts[b]) for b in bs]))
    total = lambda k: {l: {x: sum(facts[b][k][l][x] for b in bs) for x in ("articles", "another_class", "unreadable")} for l in LABELS}
    return {
        "blocks_used_primary": bs, "blocks_used_split": sp, "blocks_left_out": bad, "complete": len(bs) == len(blocks),
        "crashes": failures.log(root / "failures"),
        "primary": {"comparison": "C minus B, test accuracy in points", **prim, "verdict": verdict(prim, boot["blocks_and_articles"]),
                    "bootstrap": boot, "accuracy_B": [round(float(x), 2) for x in 100 * B.mean(1)],
                    "accuracy_C": [round(float(x), 2) for x in 100 * C.mean(1)]},
        "key_secondary": {"by_judge_on_test_article": key,
                          "recall_C-B": {l: on(gold == l) for l in LABELS}, "named_pair": ["Sci/Tech", "Business"]},
        "exploratory": {
            "by_class_and_judge": by_class,
            "steps": {k: {"what": STEPS[k], **paired(diff[k])} for k in STEPS},
            "step_gaps": {f"({x}) - ({y})": paired(diff[x] - diff[y]) for x, y in (("B-F", "C-B"), ("D-C", "C-B"), ("B-F", "D-C"))},
            "recall_diffs": {k: {l: paired(rec[k[0]][l] - rec[k[2]][l]) for l in LABELS} for k in STEPS if k != "C-B"},
            "total_shown": bool(paired(diff["D-F"])["ci95"][0] > 0)},
        "accuracy": {c: {"mean": float(acc[c].mean()), "sd": float(acc[c].std(ddof=1)), "per_block": [round(float(x), 2) for x in acc[c]]} for c in CONDS},
        "recall": {c: {l: float(rec[c][l].mean()) for l in LABELS} for c in CONDS},
        "unreadable": {c: int(sum(p is None for b in bs if c in ok[b] for p, _ in ok[b][c])) for c in CONDS},
        "not_exact_label": {c: int(sum(not s for b in bs if c in ok[b] for _, s in ok[b][c])) for c in CONDS},
        "judge_on_test": miss_split(ans, test["labels"]),
        "filter": {"per_block": facts, "predicted_kept": [float(x) for x in pred], "mean_kept": [float(x) for x in kept.mean(0)],
                   "mean_abs_error_of_prediction": float(np.abs(kept - pred).mean()),
                   "mean_error_rate_F": mean(lambda f: f["error_rate"]["F"]),
                   "not_returned": {k: total(k) for k in ("not_returned_block", "not_returned_dropped_correct", "not_returned_C")}},
        "gate_G4": {"not_returned_share_C": mean(lambda f: f["not_returned_share_C"]), "pass": mean(lambda f: f["not_returned_share_C"]) >= G4_MIN}}


def tables(r):
    f = lambda x: f"{x['mean']:+.1f} | {x['ci95'][0]:+.1f} to {x['ci95'][1]:+.1f} | {x['sd']:.1f} | {x['p_t']:.3f} | {x['p_signflip']:.3f} | {x['positive']}/{x['n']}"
    head = " | Mean | 95% t interval | SD | p (t) | p (sign flip) | Blocks above 0 |\n|---|---|---|---|---|---|---|"
    p, v = r["primary"], r["primary"]["verdict"]; b2 = p["bootstrap"]
    o = [f"Blocks used for C minus B: {len(r['blocks_used_primary'])}. For the split: {len(r['blocks_used_split'])}. "
         f"Left out: {r['blocks_left_out'] or 'none'}. Crashes: {len(r['crashes'])}.", "",
         "## Primary: C minus B (accuracy points, all blocks)", "", "|" + head, f"| C-B | {f(p)} |", "",
         v["text"] + (" FRAGILE: " + "; ".join(v["fragile_because"]) + "." if v["fragile"] else ""), "",
         "Bootstrap 95%: articles only {:+.1f} to {:+.1f}, blocks and articles {:+.1f} to {:+.1f}.".format(*b2["articles_only"], *b2["blocks_and_articles"]), "",
         "## Key secondary: C minus B by what the judge does with the test article", "", "|" + head]
    o += [f"| judge {'returns' if k == 'returned' else 'does not return'} the label, {x['articles']} articles, B {x['B']:.1f}%, C {x['C']:.1f}% | {f(x['C-B'])} |"
          for k, x in r["key_secondary"]["by_judge_on_test_article"].items()]
    o += [f"| recall {l}{' (named pair)' if l in r['key_secondary']['named_pair'] else ''} | {f(x)} |" for l, x in r["key_secondary"]["recall_C-B"].items()]
    o += ["", "## Exploratory steps (blocks 0 to 9)", "", "|" + head]
    o += [f"| {k} {x['what']} | {f(x)} |" for k, x in r["exploratory"]["steps"].items()]
    o += [f"| {k} | {f(x)} |" for k, x in r["exploratory"]["step_gaps"].items()]
    o += ["", "## Accuracy and recall (%, blocks 0 to 9)", "", "| Set | Accuracy | SD | " + " | ".join(LABELS) + " |", "|---" * 7 + "|"]
    o += [f"| {c} | {r['accuracy'][c]['mean']:.1f} | {r['accuracy'][c]['sd']:.1f} | " + " | ".join(f"{r['recall'][c][l]:.1f}" for l in LABELS) + " |" for c in CONDS]
    o += ["", "## Accuracy per block (%)", "", "| Block | F | B | C | D | C-B |", "|---" * 6 + "|"]
    for i, b in enumerate(r["blocks_used_primary"]):
        j = r["blocks_used_split"].index(b) if b in r["blocks_used_split"] else None
        fd = [f"{r['accuracy'][c]['per_block'][j]:.1f}" if j is not None else "" for c in "FD"]
        o.append(f"| {b} | {fd[0]} | {p['accuracy_B'][i]:.1f} | {p['accuracy_C'][i]:.1f} | {fd[1]} | {p['diffs'][i]:+.1f} |")
    o += ["", "## What the filter kept", "", "| Block | Kept | " + " | ".join(LABELS) + " | Wrong labels left | Correct dropped | Articles of C whose label the judge does not return |", "|---" * 9 + "|"]
    for b in r["blocks_used_primary"]:
        x = r["filter"]["per_block"][b]
        o.append(f"| {b} | {x['n']} | " + " | ".join(map(str, x["kept_by_label"])) + f" | {x['wrong']} ({x['error_rate']['F']:.1%}) | {x['correct_dropped']} | {x['not_returned_share_C']:.1%} |")
    q = r["filter"]["predicted_kept"]
    o.append(f"| predicted | {sum(q):.0f} | " + " | ".join(f"{x:.0f}" for x in q) + " | | | |")
    o += ["", "## When the judge does not return the label: another class or an unreadable answer", "", "| Articles | Class | Number | Another class | Unreadable |", "|---" * 5 + "|"]
    for name, t in (("all training articles", r["filter"]["not_returned"]["not_returned_block"]),
                    ("correctly labelled, dropped by the filter", r["filter"]["not_returned"]["not_returned_dropped_correct"]),
                    ("in C", r["filter"]["not_returned"]["not_returned_C"]), ("test articles", r["judge_on_test"])):
        o += [f"| {name} | {l} | {x['articles']} | {x['another_class']} | {x['unreadable']} |" for l, x in t.items()]
    return "\n".join(o) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=str(ROOT)); a = ap.parse_args(); root = Path(a.root)
    r = analyse(root, range(N_BLOCKS)); write_json(root / "results.json", r); t = tables(r); write_atomic(root / "tables.md", t); print(t)


if __name__ == "__main__":
    main()
