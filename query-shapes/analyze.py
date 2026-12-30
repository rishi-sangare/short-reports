"""Reads only raw outputs (raw/preds, raw/meta, raw/filesets.json) and the frozen
test items, writes results.json and tables.md.   python analyze.py [--root DIR]"""
import argparse, collections, json, os, random
import numpy as np
from canon import canon, clauses, has_op, is_op, op_right, split
from frames import OLD, OPS, REPAIR, UNSEEN
from stats import SESOI, decide, interval, signflip, stuck

KNOWN = 0.30     # gate 2: an operator is new if zero-repair runs write its clause right at most this often
PRIMARY_DOSE, SEEDS = 40, 8
NAMES = {"or": "or", "notest": "no tests", "lang": "language"}


def load(p):
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def pred_text(raw):
    return raw.strip().splitlines()[0].strip().strip("`") if raw.strip() else ""


def without_op(q, op):
    """The gold query with the asked-for operator removed: 'or' keeps only the first name."""
    out = []
    for p in split(q):
        if op == "or" and p.startswith("("):
            out.append(p[1:].split(" or ")[0])
        elif not (op == "notest" and p.startswith("-file:")) and not (op == "lang" and p.startswith("lang:")):
            out.append(p)
    return " ".join(out)


def one_frame(op, seed):
    return list(REPAIR[op])[(seed + OPS.index(op)) % 4]


def rest_right(pred, gold, op):
    """Everything except the asked-for operator is right. For 'or' the names belong to the operator part.
    A top-level 'A or B repo:x' ties the repository to B only, so its rest counts as wrong."""
    mine = (lambda c: c[0] in ("or", "term", "sym")) if op == "or" else (lambda c: is_op(c, op))
    return {c for c in clauses(pred) if not mine(c)} == {c for c in clauses(gold) if not mine(c)}


KINDS = ["all right", "operator right, another clause wrong", "operator wrong, rest right", "both wrong"]


def kind(r):
    return KINDS[0] if r["ok"] else KINDS[1] if r["op_right"] else KINDS[2] if r["rest_right"] else KINDS[3]


def gate2(rows_by_run):
    """rows_by_run: scored rows of the zero-repair runs. Share of unseen-frame items with the operator clause right."""
    out = {}
    for op in OPS:
        un = [[r for r in rows if r["op"] == op and r["frame"] in UNSEEN[op]] for rows in rows_by_run]
        p = float(np.mean([np.mean([r["op_right"] for r in u]) for u in un]))
        out[op] = {"operator_clause_right": round(p, 4), "exact": round(float(np.mean([np.mean([r["ok"] for r in u]) for u in un])), 4),
                   "pass_mark": KNOWN, "passed": p <= KNOWN}
    return out


def rate(x):
    x = [bool(v) for v in x]
    return {"k": int(sum(x)), "n": len(x), "p": round(sum(x) / len(x), 4) if x else None}


def score_rows(test, preds, fs=None):
    """One scored row per test item. preds: rid -> raw answer. fs: file sets, or None."""
    rows = []
    for t in test:
        q = pred_text(preds[t["rid"]])
        c, g = canon(q), canon(t["query"])
        bad = c[0] == "bad"
        info, ginfo = (fs or {}).get(q), (fs or {}).get(t["query"])
        rows.append({"rid": t["rid"], "frame": t["frame"], "op": t["op"], "pred": q, "ok": c == g,
                     "valid": info[0] if info else (False if not q else None),
                     "ops": [] if bad else [o for o in OPS if has_op(c, o)],
                     "op_right": (not bad) and op_right(c, g, t["op"]) if t["op"] else None,
                     "rest_right": (not bad) and rest_right(c, g, t["op"]) if t["op"] else None,
                     "same": bool(info and ginfo and info[0] and info[1:] == ginfo[1:]) if fs else None})
    return rows


def score(root):
    test = load(f"{root}/data/test.jsonl")
    fs = json.load(open(f"{root}/raw/filesets.json")) if os.path.exists(f"{root}/raw/filesets.json") else {}
    out = {}
    for f in sorted(os.listdir(f"{root}/raw/preds")):
        if not f.endswith(".jsonl") or f.startswith("smoke"):
            continue
        preds = {p["rid"]: p["raw"] for p in load(f"{root}/raw/preds/{f}")}
        assert set(preds) == {t["rid"] for t in test}, f"{f}: items do not match the test set"
        out[f[:-6]] = score_rows(test, preds, fs)
    return test, fs, out


def analyze(root):
    test, fs, S = score(root)
    cfg = json.load(open(f"{root}/raw/config.json")) if os.path.exists(f"{root}/raw/config.json") else {"steps": 250, "drop160": False, "fallback": False}
    unseen = [f for op in OPS for f in UNSEEN[op]]
    U = [i for i, t in enumerate(test) if t["frame"] in unseen]
    strata = np.array([test[i]["frame"] for i in U])
    res = {"config": cfg, "n_test": len(test), "n_unseen": len(U), "sesoi": SESOI}
    meta = {n: json.load(open(f"{root}/raw/meta/{n}.json")) for n in S if os.path.exists(f"{root}/raw/meta/{n}.json")}
    runs = {n: tuple(n.replace("-d", " ").replace("-s", " ").split()) for n in S if not n.startswith("base")}
    runs = {n: (a, int(d), int(s)) for n, (a, d, s) in runs.items()}
    res["runs_found"] = sorted(runs)
    mat = lambda arm, dose, idx, key="ok": np.array([[float(S[f"{arm}-d{dose}-s{s}"][i][key]) for i in idx]
                                                       for s in range(SEEDS) if f"{arm}-d{dose}-s{s}" in S])

    # ---- gate 2 first, because the primary result is also shown without an operator that fails it
    zero = [S[n] for n in sorted(runs) if runs[n][0] == "zero"]
    g2 = gate2(zero) if zero else {}

    # ---- primary
    a, b = mat("spread", PRIMARY_DOSE, U), mat("one", PRIMARY_DOSE, U)
    if a.shape == b.shape == (SEEDS, len(U)):
        opof = np.array([test[i]["op"] for i in U])
        ao, bo = mat("spread", PRIMARY_DOSE, U, "op_right"), mat("one", PRIMARY_DOSE, U, "op_right")
        r4 = lambda v: round(float(v), 4)

        def compare(x, y, k=slice(None)):
            m, lo, hi, se, p = interval((x - y)[:, k], strata[k])
            return {"spread": r4(x[:, k].mean()), "one_frame": r4(y[:, k].mean()), "difference": r4(m), "ci95": [r4(lo), r4(hi)], "se": r4(se), "p": round(p, 5),
                    "stuck": stuck(x[:, k].mean(), y[:, k].mean()), "seed_differences": [r4(v) for v in (x - y)[:, k].mean(1)]}

        def raw4(k=slice(None)):       # not rounded, for the rule
            _, lo, hi, _, _ = interval((a - b)[:, k], strata[k])
            return a[:, k].mean(), b[:, k].mean(), lo, hi

        res["by_operator"] = {op: compare(a, b, opof == op) for op in OPS}
        res["primary"] = {"measure": "exact match after canonicalising, 9 unseen frames, 40 examples per operator", **compare(a, b),
                          "p_signflip_not_used": round(signflip(a - b), 5), "verdict": decide(raw4(), {op: raw4(opof == op) for op in OPS})}
        res["primary"]["operators_at_floor_or_ceiling"] = {op: v["stuck"] for op, v in res["by_operator"].items() if v["stuck"]}
        res["primary"]["difference_or_only"] = {k: res["by_operator"]["or"][k] for k in ("difference", "ci95", "stuck")}
        # secondary: the operator clause alone
        res["operator_clause"] = {"all": compare(ao, bo), **{op: compare(ao, bo, opof == op) for op in OPS}}
        lo, hi = res["primary"]["ci95"]
        l2, h2 = res["operator_clause"]["all"]["ci95"]
        res["primary"]["operator_clause_moves_the_same_way"] = bool((lo > 0 and l2 > 0) or (hi < 0 and h2 < 0))
        # what the answers look like, 8 seeds x 90 items per cell
        res["answer_kinds"] = {}
        for arm in ("spread", "one"):
            for op in OPS:
                c = collections.Counter(kind(S[f"{arm}-d40-s{s}"][i]) for s in range(SEEDS) for i in U if test[i]["op"] == op)
                res["answer_kinds"][f"{arm}:{op}"] = {k: c[k] for k in KINDS}
        keep = [op for op in OPS if g2 and g2[op]["passed"]]
        if g2 and len(keep) < 3:
            res["primary_without_known_operators"] = {"left_out": [op for op in OPS if op not in keep], **(compare(a, b, np.isin(opof, keep)) if keep else {})}
        res["by_frame"] = {}
        for f in unseen:
            k = strata == f
            res["by_frame"][f] = {"spread": round(a[:, k].mean(), 4), "one_frame": round(b[:, k].mean(), 4),
                                  "spread_op_right": round(ao[:, k].mean(), 4),
                                  "one_frame_op_right": round(bo[:, k].mean(), 4)}
        # the one-frame arm has 4 frame combinations with 2 runs each; no single frame can be read off from this
        res["one_frame_by_combination"] = [
            {"frames": [one_frame(op, s) for op in OPS], "seeds": [s, s + 4],
             **{key: [r4(m[t, k].mean()) for t in (s, s + 4)] for key, m, k in
                [("unseen_exact", b, slice(None))] + [(f"{op}_exact", b, opof == op) for op in OPS]}} for s in range(4)]
    else:
        res["primary"] = {"verdict": "runs missing", "shape": [list(a.shape), list(b.shape)]}

    # ---- per run (all exploratory except the parts used above)
    res["per_run"] = {}
    for n, rows in S.items():
        arm, dose, seed = runs.get(n, (n, None, None))
        e = {"arm": arm, "dose": dose, "seed": seed}
        for op in OPS:
            un = [r for r in rows if r["op"] == op and r["frame"] in UNSEEN[op]]
            e[op] = {"unseen_exact": rate(r["ok"] for r in un), "unseen_op_right": rate(r["op_right"] for r in un),
                     "seen_frames_exact": rate(r["ok"] for r in rows if r["op"] == op and r["frame"] in REPAIR[op])}
            if arm == "one":
                e[op]["trained_frame"] = one_frame(op, seed)
                e[op]["trained_frame_exact"] = rate(r["ok"] for r in rows if r["frame"] == one_frame(op, seed))
                e[op]["other_three_frames_exact"] = rate(r["ok"] for r in rows if r["op"] == op and r["frame"] in REPAIR[op] and r["frame"] != one_frame(op, seed))
            c = collections.Counter(kind(r) for r in un)
            e[op]["answer_kinds"] = {k: c[k] for k in KINDS}
            wrong = [r for r in un if not r["ok"]]
            e[op]["wrong"] = len(wrong)
            e[op]["wrong_but_valid_and_operator_missing"] = sum(bool(r["valid"]) and op not in r["ops"] for r in wrong)
            e[op]["overuse"] = rate(op in r["ops"] for r in rows if r["op"] != op)
            e[op]["overuse_old_shapes"] = rate(op in r["ops"] for r in rows if r["op"] is None)
        e["unseen_exact"] = rate(r["ok"] for r in rows if r["frame"] in unseen)
        e["old_exact"] = rate(r["ok"] for r in rows if r["op"] is None)
        if fs:
            e["valid"] = rate(r["valid"] for r in rows)
            e["unseen_same_files"] = rate(r["same"] for r in rows if r["frame"] in unseen)
            e["unseen_same_files_but_not_exact"] = sum(r["same"] and not r["ok"] for r in rows if r["frame"] in unseen)
            e["unseen_same_files_operator_missing"] = sum(r["same"] and r["op"] not in r["ops"] for r in rows if r["frame"] in unseen)
        if n in meta:
            e["train_s"], e["total_s"] = round(meta[n].get("train_s", 0), 1), round(meta[n]["total_s"], 1)
            if "repair_slots" in meta[n]:
                e["repair_slots"], e["repair_examples_seen"] = meta[n]["repair_slots"], meta[n]["repair_examples_seen"]
            if meta[n].get("loss"):
                e["last_loss"] = meta[n]["loss"][-1]["train_loss"]
        res["per_run"][n] = e

    # ---- dose curve: means over the runs that exist, with every seed value
    res["dose_curve"] = {}
    for n, (arm, dose, seed) in sorted(runs.items(), key=lambda x: (x[1][1], x[1][0], x[1][2])):
        c = res["dose_curve"].setdefault(f"{arm}-{dose}", {"seeds": [], "unseen": [], "old": [], **{op: [] for op in OPS}})
        e = res["per_run"][n]
        c["seeds"].append(seed); c["unseen"].append(e["unseen_exact"]["p"]); c["old"].append(e["old_exact"]["p"])
        for op in OPS:
            c[op].append(e[op]["unseen_exact"]["p"])
    # ---- gates
    g = {}
    if "zero-d0-s0" in S:
        g["gate1_old_shapes"] = {**res["per_run"]["zero-d0-s0"]["old_exact"], "pass_mark": 0.80, "passed": res["per_run"]["zero-d0-s0"]["old_exact"]["p"] >= 0.80}
        z = [n for n in runs if runs[n][0] == "zero"]
        g["gate2_operator_unknown"] = g2
        zo = float(np.mean([res["per_run"][n]["old_exact"]["p"] for n in z]))
        g["gate3_old_shapes_kept"] = {k: {"change": round(float(np.mean(v["old"])) - zo, 4), "passed": float(np.mean(v["old"])) - zo >= -0.05}
                                      for k, v in res["dose_curve"].items() if not k.startswith("zero")}
    res["gates"] = g
    # ---- what same-results scoring cannot see
    if fs:
        res["blind_to_dropped_operator"] = {op: rate(fs[t["query"]][1:] == fs[without_op(t["query"], op)][1:] for t in test if t["op"] == op and t["frame"] in unseen) for op in OPS}
    # ---- 50 wrong answers for reading by hand
    pool = [(n, r) for n, rows in sorted(S.items()) if n in runs and runs[n][1] == PRIMARY_DOSE for r in rows if r["frame"] in unseen and not r["ok"]]
    gold = {t["rid"]: t for t in test}
    pick = random.Random(50).sample(pool, min(50, len(pool)))
    with open(f"{root}/hand_check.jsonl", "w") as fh:
        for n, r in pick:
            fh.write(json.dumps({"run": n, "request": gold[r["rid"]]["request"], "gold": gold[r["rid"]]["query"], "pred": r["pred"], "op": r["op"],
                                 "script_says_operator_missing": r["op"] not in r["ops"], "valid": r["valid"], "hand_label": ""}) + "\n")
    json.dump(res, open(f"{root}/results.json", "w"), indent=1)
    tables(res, f"{root}/tables.md")
    return res


def pc(x):
    return "" if x is None else f"{100*x:.1f}"


def tables(r, path):
    L = []
    p = r["primary"]
    L += ["## Primary comparison", "", "40 examples per operator, 9 unseen frames, exact match in percent.", "",
          "| | Spread over 4 frames | One frame | Difference | 95% interval | At floor or ceiling |", "|---|---|---|---|---|---|"]
    if "difference" in p:
        L.append(f"| All operators ({r['n_unseen']} items, 8 seeds) | {pc(p['spread'])} | {pc(p['one_frame'])} | {pc(p['difference'])} | {pc(p['ci95'][0])} to {pc(p['ci95'][1])} | {p['stuck'] or 'no'} |")
        for op, v in r["by_operator"].items():
            L.append(f"| {NAMES[op]} | {pc(v['spread'])} | {pc(v['one_frame'])} | {pc(v['difference'])} | {pc(v['ci95'][0])} to {pc(v['ci95'][1])} | {v['stuck'] or 'no'} |")
        w = r.get("primary_without_known_operators")
        if w and "difference" in w:
            L.append(f"| Without {', '.join(NAMES[o] for o in w['left_out'])} (failed gate 2) | {pc(w['spread'])} | {pc(w['one_frame'])} | {pc(w['difference'])} | {pc(w['ci95'][0])} to {pc(w['ci95'][1])} | {w['stuck'] or 'no'} |")
        o = p["difference_or_only"]
        L += ["", f"Verdict by the fixed rule: {p['verdict']}. Difference for 'or' alone: {pc(o['difference'])} ({pc(o['ci95'][0])} to {pc(o['ci95'][1])}). "
              f"p = {p['p']}. Sign-flip p, not used by the rule: {p['p_signflip_not_used']}. Seed differences: {', '.join(pc(x) for x in p['seed_differences'])}."]
        if p["verdict"] in ("spread_better", "one_frame_better"):
            L += ["", "The operator clause alone " + ("moves the same way, with its interval also clear of zero." if p["operator_clause_moves_the_same_way"] else
                  "does not clearly move the same way. The result is only about whole queries being right on new frames.")]
        L += ["", "## Operator clause right, whatever the other clauses say (secondary)", "", "| | Spread | One frame | Difference | 95% interval |", "|---|---|---|---|---|"]
        L += [f"| {'All operators' if k == 'all' else NAMES[k]} | {pc(v['spread'])} | {pc(v['one_frame'])} | {pc(v['difference'])} | {pc(v['ci95'][0])} to {pc(v['ci95'][1])} |" for k, v in r["operator_clause"].items()]
        L += ["", "## Kinds of answer on unseen frames, 8 seeds x 90 items per row (secondary)", "", "| Arm | Operator | " + " | ".join(KINDS) + " |", "|---|---|" + "---|" * len(KINDS)]
        L += ["| {} | {} | ".format("Spread" if k.startswith("spread") else "One frame", NAMES[k.split(":")[1]]) + " | ".join(str(v[x]) for x in KINDS) + " |" for k, v in r["answer_kinds"].items()]
        L += ["", "## One-frame arm: 4 frame combinations, 2 runs each (exploratory)", "", "All three operators are repaired in the same run, so no row says anything about one frame alone.", "",
              "| Frames for or, no tests, language | Seeds | All | or | no tests | language |", "|---|---|---|---|---|---|"]
        L += [f"| {', '.join(c['frames'])} | {c['seeds'][0]}, {c['seeds'][1]} | " + " | ".join(", ".join(pc(x) for x in c[k]) for k in ["unseen_exact"] + [f"{o}_exact" for o in OPS]) + " |" for c in r["one_frame_by_combination"]]
        L += ["", "## Unseen frames at 40 examples (exploratory)", "", "| Frame | Spread | One frame | Spread, operator clause right | One frame, operator clause right |", "|---|---|---|---|---|"]
        L += [f"| {f} | {pc(v['spread'])} | {pc(v['one_frame'])} | {pc(v['spread_op_right'])} | {pc(v['one_frame_op_right'])} |" for f, v in r["by_frame"].items()]
    else:
        L += ["", "Runs are missing: " + str(p)]
    L += ["", "## Repair examples mixed into a fixed-length run, unseen frames (exploratory)", "", "| Arm and dose | Seeds | All | or | no tests | language | Old shapes | Each seed |", "|---|---|---|---|---|---|---|---|"]
    for k, v in r["dose_curve"].items():
        mean = lambda x: pc(float(np.mean(x)))
        L.append(f"| {k} | {len(v['seeds'])} | {mean(v['unseen'])} | " + " | ".join(mean(v[o]) for o in OPS) + f" | {mean(v['old'])} | {', '.join(pc(x) for x in v['unseen'])} |")
    L += ["", "## Every run and baseline (exploratory)", "", "| Run | Unseen exact | Unseen same files | Old shapes | Wrong | of which valid with operator missing | Overuse: or, no tests, language | Repair slots: or, no tests, language |", "|---|---|---|---|---|---|---|---|"]
    for n, e in r["per_run"].items():
        L.append(f"| {n} | {e['unseen_exact']['k']}/{e['unseen_exact']['n']} | {e.get('unseen_same_files', {}).get('k', '')} | {e['old_exact']['k']}/{e['old_exact']['n']} | "
                 f"{sum(e[o]['wrong'] for o in OPS)} | {sum(e[o]['wrong_but_valid_and_operator_missing'] for o in OPS)} | {', '.join(str(e[o]['overuse']['k']) + '/' + str(e[o]['overuse']['n']) for o in OPS)} | {', '.join(str(e['repair_slots'][o]) for o in OPS) if 'repair_slots' in e else ''} |")
    if "blind_to_dropped_operator" in r:
        L += ["", "## Unseen test items where dropping the operator leaves the file set unchanged", ""] + [f"- {NAMES[o]}: {v['k']} of {v['n']}" for o, v in r["blind_to_dropped_operator"].items()]
    L += ["", "## Gates", "", "```", json.dumps(r["gates"], indent=1), "```"]
    open(path, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.abspath(__file__)))
    r = analyze(ap.parse_args().root)
    print(json.dumps(r["primary"], indent=1))
