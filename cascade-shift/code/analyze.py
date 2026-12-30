"""Reads raw outputs only and writes results/results.json and results/tables/*.csv.

    python code/analyze.py [--raw raw] [--out results] [--boot 2000] [--streams 1000]

Every rule here is described in PROTOCOL.md. Section numbers in comments point there.
"""
import argparse
import csv
import json
import os
import re
from itertools import product

import numpy as np
from scipy import stats

from common import (BUDGET, DATA, FOLDS, KINDS, PILOT_KIND, RAW, ROOT, clauses, keeps_filters, read_jsonl,
                    write_json)

HIDE = FOLDS[1:]                       # HIDE[i] hides KINDS[i]
NK = len(KINDS)
SIGN = np.array(list(product([1, -1], repeat=NK)))
WINDOW, STREAM_LEN, MIXES = 200, 1000, (0.1, 0.3, 0.6)
MIN_CLASS = 10
# Three ways to call an answer right (section 4). The first is the main one for the second question.
LABELS = ("filters", "files", "exact")
FAMILIAR_TOL, FOLD_RANGE, MIN_ACC = 0.05, (0.10, 0.30), 0.75


# ---------- small tools ----------
def threshold(conf, w=None):
    """Escalate when conf < threshold. With n scores this sends floor(0.2 n) of them on (fewer if tied)."""
    o = np.argsort(conf, kind="stable")
    c = np.cumsum(np.ones(len(conf)) if w is None else w[o])
    k = np.floor(BUDGET * c[-1] + 1e-9)
    return conf[o][np.searchsorted(c, k, side="right")]


def t_interval(x):
    x = np.asarray(x, float)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
    q = stats.t.ppf(0.975, len(x) - 1)
    return {"mean": m, "lo": m - q * se, "hi": m + q * se, "sd": x.std(ddof=1), "n": len(x)}


def sign_flip(x):
    """Exact two-sided sign-flip test of mean zero."""
    x = np.asarray(x, float)
    s = SIGN[: 2 ** len(x), -len(x):] if len(x) < NK else SIGN
    m = np.abs((s * x).mean(1))
    return float((m >= abs(x.mean()) - 1e-12).mean())


def auroc(score, good):
    """Chance that a right answer scores above a wrong one, ties count half."""
    good = np.asarray(good, bool)
    r = stats.rankdata(score)
    p, n = good.sum(), (~good).sum()
    return float((r[good].sum() - p * (p + 1) / 2) / (p * n)) if p and n else float("nan")


def pct(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))] if len(x) else None


# ---------- loading ----------
def loose(r):
    """A term_in_dir request that asks for a definition, although its reference query wants a plain word (section 10).
    The searched word itself is taken out first, because in two test requests it is the word "declarations"."""
    word = r["gold"].split(" ")[0]
    return r["kind"] == "term_in_dir" and bool(re.search("defin|declar", r["nl"].replace(word, ""), re.I))


def load(raw, data=DATA):
    test, valid = read_jsonl(os.path.join(data, "test.jsonl")), read_jsonl(os.path.join(data, "valid.jsonl"))
    search = {r["query"]: r for r in read_jsonl(os.path.join(raw, "search.jsonl"))}
    for g in {r["gold"] for r in test + valid}:
        assert search[g]["status"] == "ok" and search[g]["n_files"] > 0, g

    def right(pred, gold):
        p = search[pred]
        files = p["status"] == "ok" and p["files_key"] == search[gold]["files_key"]
        return {"files": files, "filters": files and keeps_filters(pred, gold), "exact": clauses(pred) == clauses(gold)}

    def nofile(pred):
        return search[pred]["status"] != "ok" or search[pred]["n_files"] == 0

    D = {"n_test": len(test), "n_valid": len(valid)}
    for name, rows in (("test", test), ("valid", valid)):
        ids = {q: i for i, q in enumerate(sorted({r["id"] for r in rows}))}
        D[name] = {"kind": np.array([KINDS.index(r["kind"]) for r in rows]), "query": np.array([ids[r["id"]] for r in rows]),
                   "nq": len(ids)}
        n = len(rows)
        for key in ("min", "mean", "min_stop"):
            D[name][key] = np.full((len(FOLDS), n), np.nan)
        for key in LABELS + ("found",):
            D[name][key] = np.zeros((len(FOLDS), n), bool)
        D[name]["loose"] = np.array([loose(r) for r in rows])
        for f, fold in enumerate(FOLDS):
            preds = read_jsonl(os.path.join(raw, "small", fold, name + ".jsonl"))
            assert [p["rid"] for p in preds] == [r["rid"] for r in rows], f"{fold}/{name} is not complete or not in order"
            for i, (p, r) in enumerate(zip(preds, rows)):
                assert p["gold"] == r["gold"]
                lp = p["logprobs"]
                D[name]["min"][f, i] = min(lp) if lp else -np.inf
                D[name]["mean"][f, i] = np.mean(lp) if lp else -np.inf
                D[name]["min_stop"][f, i] = min(lp + ([p["stop_logprob"]] if p["stop_logprob"] is not None else [])) \
                    if lp else -np.inf
                for lab, v in right(p["pred"], r["gold"]).items():
                    D[name][lab][f, i] = v
                D[name]["found"][f, i] = not nofile(p["pred"])
    D["big"] = {lab: np.full((len(FOLDS), len(test)), np.nan) for lab in LABELS}     # nan = the big model was not asked
    pos = {r["rid"]: i for i, r in enumerate(test)}
    want = json.load(open(os.path.join(data, "big_requests.json")))
    for f, fold in enumerate(FOLDS[1:], 1):
        rows = read_jsonl(os.path.join(raw, "big", fold, "test.jsonl"))
        assert [r["rid"] for r in rows] == want[fold], f"big {fold} is not complete"
        for r in rows:
            for lab, v in right(r["pred"], r["gold"]).items():
                D["big"][lab][f, pos[r["rid"]]] = v
    D["search"] = {"n": len(search), "unstable": sum(not r["stable"] for r in search.values()),
                   "incomplete": sum(r["incomplete"] for r in search.values())}
    return D


# ---------- the primary quantity ----------
def rates(T, V, wt=None, wv=None, key="min"):
    """Escalation rate of every kind under every model, with each model's own threshold; plus the 'all' model's
    rates when its threshold comes from validation requests without kind K. `key` is the confidence score."""
    wt = np.ones(len(T["kind"])) if wt is None else wt
    wv = np.ones(len(V["kind"])) if wv is None else wv
    onehot = np.eye(NK)[T["kind"]] * wt[:, None]
    tot = onehot.sum(0)

    def esc(f, drop):
        keep = np.ones(len(V["kind"]), bool) if drop is None else V["kind"] != drop
        th = threshold(V[key][f][keep], wv[keep])
        return (T[key][f] < th) @ onehot / tot, th
    R, th = np.zeros((NK + 1, NK)), np.zeros(NK + 1)
    R[0], th[0] = esc(0, None)
    swap = np.zeros(NK)
    for k in range(NK):
        R[k + 1], th[k + 1] = esc(k + 1, k)
        swap[k] = esc(0, k)[0][k]
    return R, th, swap


def contrasts(R, swap):
    """rise = the primary number of each kind: its rate under the model that never saw it, minus the mean rate of the
    same requests under the nine models that did see it and had another kind hidden. The rest is secondary."""
    i = np.arange(NK)
    hidden = R[i + 1, i]
    seen = np.array([np.delete(R[1:, k], k).mean() for k in i])
    return {"rate_hidden": hidden, "rate_seen": seen, "rise": hidden - seen, "minus_all": hidden - R[0],
            "threshold_part": swap - R[0], "training_part": hidden - swap}


def decide(c):
    """Section 5: one interval and one exact test on the ten rises, then the wording rule."""
    d = c["rise"]
    prim, p = t_interval(d), sign_flip(d)
    clear = (prim["lo"] > 0 or prim["hi"] < 0) and p < 0.05
    side = np.sign(prim["mean"])
    rest = t_interval(np.delete(d, np.argsort(-side * d)[:2]))
    concentrated = bool(clear and not (rest["lo"] > 0 or rest["hi"] < 0))
    verdict = "no reliable change" if not clear else \
        ("rise" if side > 0 else "fall") + (", carried by one or two kinds" if concentrated else "")
    return {"primary": prim, "sign_flip_p": p, "hidden_minus_all": t_interval(c["minus_all"]),
            "without_two_largest": rest, "verdict": verdict}


# ---------- everything else ----------
def bootstrap(D, B, rng):
    """Resamples queries within kind in test and validation, and sets every threshold again."""
    T, V = D["test"], D["valid"]
    out = {k: [] for k in ("rise", "minus_all")}
    groups = [(S, [np.unique(S["query"][S["kind"] == k]) for k in range(NK)]) for S in (T, V)]
    for _ in range(B):
        ws = []
        for S, qs in groups:
            c = np.zeros(S["nq"])
            for q in qs:
                np.add.at(c, rng.choice(q, len(q)), 1)
            ws.append(c[S["query"]])
        R, _, swap = rates(T, V, *ws)
        c = contrasts(R, swap)
        for k in out:
            out[k].append(c[k])
    return {k: np.array(v) for k, v in out.items()}


def boot_queries(q, stat, B, rng):
    ids = np.unique(q)
    rows = [np.where(q == i)[0] for i in ids]
    return [stat(np.concatenate([rows[j] for j in rng.integers(0, len(ids), len(ids))])) for _ in range(B)]


def sensitivity(D):
    """Section 8: the primary number again with one choice changed. None of these changes the verdict."""
    T, V, out = D["test"], D["valid"], {}

    def add(name, key="min", wt=None, leave_out=()):
        R, _, swap = rates(T, V, wt, key=key)
        keep = [k for k in range(NK) if KINDS[k] not in leave_out]
        d = contrasts(R, swap)["rise"][keep]
        out[name] = {**t_interval(d), "sign_flip_p": sign_flip(d), "per_kind": {KINDS[k]: x for k, x in zip(keep, d)}}
    add("primary")
    add("score counts the stop token", "min_stop")
    add("score is the mean log probability", "mean")
    add("without the loosely worded term_in_dir requests", wt=(~T["loose"]).astype(float))
    add("without term_in_dir and sym_in_dir", leave_out=("term_in_dir", "sym_in_dir"))
    add("without " + PILOT_KIND, leave_out=(PILOT_KIND,))
    return out


def secondary(D, th, B, rng):
    """One record per kind and per meaning of 'right'."""
    T, out = D["test"], []
    for k, kind in enumerate(KINDS):
        rows = np.where(T["kind"] == k)[0]
        f = k + 1
        others = [j + 1 for j in range(NK) if j != k]
        esc = T["min"][f, rows] < th[f]
        e20 = T["min"][f, rows] < threshold(T["min"][f, rows])
        for lab in LABELS:
            rec = {"kind": kind, "right_means": lab, "n_requests": len(rows)}
            for name, g in (("hidden", f), ("seen", 0)):                 # seen = the 'all' model
                good = T[lab][g, rows]
                nr, nw = int(good.sum()), int((~good).sum())
                rec.update({name + "_accuracy": good.mean(), name + "_n_right": nr, name + "_n_wrong": nw})
                enough = min(nr, nw) >= MIN_CLASS
                for sig in ("min", "mean", "min_stop", "found"):
                    s = T[sig][g, rows].astype(float)
                    rec[f"{name}_auroc_{sig}"] = auroc(s, good) if enough else None
                    if sig == "min":
                        rec[name + "_auroc_min_ci"] = pct(boot_queries(
                            T["query"][rows], lambda i: auroc(s[i], good[i]), B, rng)) if enough else None
            rec["seen_accuracy_nine_models"] = T[lab][np.ix_(others, rows)].mean()
            small, big = T[lab][f, rows].astype(float), D["big"][lab][f, rows]
            assert not np.isnan(big).any()
            gain = big - small
            rec["big_accuracy"] = big.mean()
            rec["best_of_both"] = np.maximum(small, big).mean()
            rec["escalation_rate"] = esc.mean()
            rec["cascade_accuracy"] = np.where(esc, big, small).mean()
            rec["random_same_rate_accuracy"] = small.mean() + esc.mean() * gain.mean()
            rec["gain_per_escalated"] = gain[esc].mean() if esc.any() else None
            rec["gain_per_random"] = gain.mean()
            # upper bound: a threshold made for this kind, which needs a label a new kind does not have
            rec["own_threshold_accuracy"], rec["own_threshold_rate"] = np.where(e20, big, small).mean(), e20.mean()
            out.append(rec)
    return out


def streams(D, th, n_streams, rng):
    """1,000-request streams mixing familiar and hidden requests: fixed threshold against a trailing quantile."""
    T, V, out = D["test"], D["valid"], []
    k40 = int(BUDGET * WINDOW)
    for k, kind in enumerate(KINDS):
        f = k + 1
        have = ~np.isnan(D["big"][LABELS[0]][f])
        new, fam = np.where(have & (T["kind"] == k))[0], np.where(have & (T["kind"] != k))[0]
        vconf = V["min"][f][V["kind"] != k]
        conf = T["min"][f]
        for mix in MIXES:
            is_new = rng.random((n_streams, STREAM_LEN)) < mix
            idx = np.where(is_new, rng.choice(new, is_new.shape), rng.choice(fam, is_new.shape))
            c = conf[idx]
            fixed = c < th[f]
            win = rng.choice(vconf, (n_streams, WINDOW))
            run = np.zeros_like(fixed)
            for t in range(STREAM_LEN):
                run[:, t] = c[:, t] < np.partition(win, k40, axis=1)[:, k40]
                win[:, t % WINDOW] = c[:, t]
            for lab in LABELS:
                s, b = T[lab][f].astype(float)[idx], D["big"][lab][f][idx]
                rec = {"hidden": kind, "mix": mix, "right_means": lab, "small_only": s.mean(), "big_only": b.mean()}
                for name, e in (("fixed", fixed), ("running", run)):
                    rec[name + "_rate"], rec[name + "_accuracy"] = e.mean(), np.where(e, b, s).mean()
                    rec[name + "_random_accuracy"] = (s.mean(1) + e.mean(1) * (b - s).mean(1)).mean()
                    rec[name + "_rate_on_new"] = e[is_new].mean()
                out.append(rec)
    return out


def repeat_gate(raw):
    rep, orig = (read_jsonl(os.path.join(raw, *p)) for p in (("repeat", "all.jsonl"), ("small", "all", "test.jsonl")))
    same = [a["rid"] == b["rid"] and a["tokens"] == b["tokens"]
            and abs(min(a["logprobs"], default=0) - min(b["logprobs"], default=0)) < 0.001 for a, b in zip(rep, orig)]
    return {"n": len(same), "same": sum(same), "pass": len(same) >= 50 and sum(same) >= 0.98 * len(same)}


def gates(D, R, raw):
    T, g = D["test"], {}
    g["G1_complete"] = {"pass": True, "note": "load() stops with an error if any answer is missing"}
    g["G2_repeatable"] = repeat_gate(raw)
    acc = {lab: [T[lab][0].mean()] + [T[lab][k + 1][T["kind"] != k].mean() for k in range(NK)] for lab in LABELS}
    g["G3_small_model_works"] = {"accuracy_on_kinds_it_saw": {lab: dict(zip(FOLDS, v)) for lab, v in acc.items()},
                                 "pass": min(acc["files"]) >= MIN_ACC}
    fam = [float(np.delete(R[k + 1], k).mean()) for k in range(NK)]
    shift = float(np.mean([np.delete(R[k + 1] - R[0], k).mean() for k in range(NK)]))
    g["G4_familiar_rate_steady"] = {"mean_shift": shift, "all_model_rate": float(R[0].mean()),
                                    "rate_per_fold": dict(zip(HIDE, fam)),
                                    "pass": abs(shift) <= FAMILIAR_TOL and all(FOLD_RANGE[0] <= x <= FOLD_RANGE[1] for x in fam)}
    g["G5_search_stable"] = {**D["search"], "pass": D["search"]["unstable"] == 0 and D["search"]["incomplete"] == 0}
    return g


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [clean(v) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (int, np.integer)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if not np.isfinite(o) else round(float(o), 6)
    return o


def table(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(clean(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=RAW)
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--streams", type=int, default=1000)
    a = ap.parse_args()
    rng = np.random.default_rng(20261230)
    D = load(a.raw)
    info = json.load(open(os.path.join(DATA, "kinds.json")))
    R, th, swap = rates(D["test"], D["valid"])
    c = contrasts(R, swap)
    dec = decide(c)
    boot = bootstrap(D, a.boot, rng)
    sec = secondary(D, th, a.boot, rng)
    sens = sensitivity(D)
    check = json.load(open(os.path.join(a.raw, "filter_check.json")))
    st = streams(D, th, a.streams, rng)
    res = {
        "primary": {**dec, "per_kind": {KINDS[k]: {
                        "rate_hidden": c["rate_hidden"][k], "rate_seen_nine_models": c["rate_seen"][k],
                        "rise": c["rise"][k], "rise_ci_query_bootstrap": pct(boot["rise"][:, k])} for k in range(NK)},
                    "mean_ci_query_bootstrap": pct(boot["rise"].mean(1))},
        "gates": gates(D, R, a.raw),
        "exploratory": {
            "sensitivity": sens,
            "split_of_hidden_minus_all": {
                "note": "threshold_part + training_part = hidden_minus_all, not the primary rise",
                "hidden_minus_all": t_interval(c["minus_all"]), "threshold_part": t_interval(c["threshold_part"]),
                "training_part": t_interval(c["training_part"])},
            "hidden_minus_all_ci_query_bootstrap": pct(boot["minus_all"].mean(1)),
            "leave_one_kind_out_mean": {KINDS[k]: np.delete(c["rise"], k).mean() for k in range(NK)},
            "by_syntax": {n: {"kinds": [KINDS[k] for k in range(NK) if info[KINDS[k]]["new_syntax"] == v],
                              "mean_rise": np.mean([c["rise"][k] for k in range(NK) if info[KINDS[k]]["new_syntax"] == v])}
                          for n, v in (("syntax no other kind has", True), ("syntax seen in other kinds", False))},
            "accuracy_all_test_requests": {lab: dict(zip(FOLDS, D["test"][lab].mean(1))) for lab in LABELS},
            "filter_check": check,
            "hidden_kind": sec,
            "streams": st},
        "settings": {"budget": BUDGET, "thresholds": dict(zip(FOLDS, th)), "bootstrap": a.boot, "streams": a.streams,
                     "n_test": D["n_test"], "n_valid": D["n_valid"]}}
    write_json(os.path.join(a.out, "results.json"), clean(res))
    tb = os.path.join(a.out, "tables")
    table(os.path.join(tb, "primary.csv"), [
        {"kind": KINDS[k], "new_syntax": info[KINDS[k]]["new_syntax"], "rate_hidden": c["rate_hidden"][k],
         "rate_seen_nine_models": c["rate_seen"][k], "rise": c["rise"][k], "rise_ci_lo": pct(boot["rise"][:, k])[0],
         "rise_ci_hi": pct(boot["rise"][:, k])[1]} for k in range(NK)])
    table(os.path.join(tb, "hidden_minus_all.csv"), [
        {"kind": KINDS[k], "rate_hidden": c["rate_hidden"][k], "rate_all_model": R[0, k], "hidden_minus_all": c["minus_all"][k],
         "threshold_part": c["threshold_part"][k], "training_part": c["training_part"][k]} for k in range(NK)])
    table(os.path.join(tb, "sensitivity.csv"), [
        {"change": n, "mean": v["mean"], "lo": v["lo"], "hi": v["hi"], "n_kinds": v["n"], "sign_flip_p": v["sign_flip_p"],
         **{k: v["per_kind"].get(k) for k in KINDS}} for n, v in sens.items()])
    table(os.path.join(tb, "filter_check.csv"), check)
    table(os.path.join(tb, "rates.csv"), [{"model": FOLDS[f], "threshold": th[f], **dict(zip(KINDS, R[f]))}
                                          for f in range(NK + 1)])
    table(os.path.join(tb, "hidden_kind.csv"), sec)
    table(os.path.join(tb, "streams.csv"), st)
    p = dec["primary"]
    print(f"primary: {p['mean']:+.3f} (95% CI {p['lo']:+.3f} to {p['hi']:+.3f}), sign-flip p {dec['sign_flip_p']:.4f}, "
          f"verdict: {dec['verdict']}")
    print("gates:", {k: bool(v["pass"]) for k, v in res["gates"].items()})


if __name__ == "__main__":
    main()
