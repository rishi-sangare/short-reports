"""Every planned number, from the raw answers.
  python recompute.py [--root DIR] [--raw DIR] [--out DIR]
Stops with exit code 2 and scores nothing if a run is missing."""
import argparse
from rc import *


def official_scorer(root):
    """Exact match by the frozen canon.py of the study, only for a sensitivity row and to compare with my own reader."""
    import importlib.util
    s = importlib.util.spec_from_file_location("canon_frozen", root + "/canon.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)

    def f(pred, gold, op):
        p, g = m.canon(pred), m.canon(gold)
        return {"ok": p == g, "op_ok": bool(op) and m.op_right(p, g, op)}
    return f


def drop_op(q, op):
    """The gold query without its operator clause. For 'or' the first name alone stays."""
    if op == "notest":
        return q.replace(" -file:_test\\.go$", "")
    if op == "lang":
        return re.sub(r"^lang:\w+ ", "", q)
    m = re.match(r"\((\S+) or [^)]*\)", q)
    return m.group(1) + q[m.end():]


def primary(sc, test, key="ok", ops=OPS, iv=interval):
    names = {a: [rname(a, 40, s) for s in range(8)] for a in ("spread", "one")}
    out = {}
    for label, use in [("pooled", list(ops))] + [(o, [o]) for o in ops]:
        idx = [i for i, t in enumerate(test) if GROUP[t["frame"]] == "unseen" and t["op"] in use]
        a, b = arr(sc, names["spread"], idx, key), arr(sc, names["one"], idx, key)
        out[label] = {**iv(a - b, [test[i]["frame"] for i in idx]), "spread": a.mean(), "one": b.mean(), "items": len(idx)}
    return out


def compute(root, raw):
    test = load_ready(raw, root)
    names = all_names()
    sc = load_scores(raw, test, names)
    R, L = {}, []
    say = L.append
    I = lambda f: [i for i, t in enumerate(test) if f(t)]
    unseen = I(lambda t: GROUP[t["frame"]] == "unseen")
    old = I(lambda t: GROUP[t["frame"]] == "old")
    uo = {o: [i for i in unseen if test[i]["op"] == o] for o in OPS}
    zeros = [rname("zero", 0, s) for s in range(4)]
    mean = lambda ns, idx, key="ok": float(arr(sc, ns, idx, key).mean())
    cells = [("zero", 0, 4), ("spread", 12, 2), ("one", 12, 2), ("spread", 40, 8), ("one", 40, 8), ("spread", 160, 2), ("one", 160, 2)]
    runs_of = lambda a, d, n: [rname(a, d, s) for s in range(n)]

    # primary
    P = primary(sc, test)
    flip = sign_flip(P["pooled"]["seed_diffs"])
    V = verdict(P["pooled"], {o: P[o] for o in OPS}, P["pooled"]["spread"], P["pooled"]["one"],
                {o: P[o]["spread"] for o in OPS}, {o: P[o]["one"] for o in OPS})
    R["primary"] = {"exact": P, "sign_flip_p": flip, "verdict": V}
    say("PRIMARY: whole query right, dose 40, 270 unseen-frame items, spread minus one-frame, points")
    for k in ["pooled"] + OPS:
        say(f"  {k:7s} spread {pct(P[k]['spread'])}  one {pct(P[k]['one'])}  diff {row(P[k])}  p {P[k]['p']:.4f}" + ("  STUCK" if k in V["stuck"] else ""))
    say(f"  outcome by the rule: {V['outcome']}" + (" (the gain may be small)" if V["gain_may_be_small"] else ""))
    say(f"  seed differences: {' '.join(f'{100 * x:+.1f}' for x in P['pooled']['seed_diffs'])}; sign-flip p {flip:.4f} (beside the rule, not used)")
    say(f"  parts of the variance: run {P['pooled']['v_run']:.3e}, item {P['pooled']['v_item']:.3e}, counted twice {P['pooled']['v_twice']:.3e}" + ("; floor used" if P["pooled"]["floor_used"] else ""))

    # secondary
    O = primary(sc, test, "op_ok")
    side = np.sign(P["pooled"]["diff"])
    carry = V["outcome"] in ("spread better", "one frame better") and (O["pooled"]["lo"] > 0 if side > 0 else O["pooled"]["hi"] < 0)
    R["operator_clause"] = {"diff": O, "may_say_operator_carried_over_better": bool(carry)}
    say("\nSECONDARY: operator clause right, same items and interval")
    for k in ["pooled"] + OPS:
        say(f"  {k:7s} spread {pct(O[k]['spread'])}  one {pct(O[k]['one'])}  diff {row(O[k])}")
    say(f"  wording 'the operator carried over better' allowed: {bool(carry)}")
    R["kinds"] = {}
    say("  four kinds, percent of answers: " + " | ".join(KINDS))
    for a, d, n in cells:
        for o in OPS:
            c = collections.Counter(sc[r][i]["kind"] for r in runs_of(a, d, n) for i in uo[o])
            tot = sum(c.values())
            R["kinds"][f"{a}-d{d}/{o}"] = {"counts": [c[k] for k in range(4)], "n": tot}
            say(f"    {a + '-d' + str(d):12s} {o:7s} " + " | ".join(pct(c[k] / tot) for k in range(4)))

    # gates
    g1 = mean(["zero-d0-s0"], old)
    g2 = {o: {"mean4": mean(zeros, uo[o], "op_ok"), "seed0": mean(["zero-d0-s0"], uo[o], "op_ok"), "exact4": mean(zeros, uo[o])} for o in OPS}
    known = [o for o in OPS if g2[o]["mean4"] > 0.30]
    z_old = mean(zeros, old)
    g3 = {f"{a}-d{d}": {"old": mean(runs_of(a, d, n), old), "change": mean(runs_of(a, d, n), old) - z_old} for a, d, n in cells[1:]}
    for v in g3.values():
        v["damage"] = v["change"] < -0.05 - 1e-12
    R["gates"] = {"gate1": {"old_exact_seed0": g1, "passed": g1 >= 0.80 - 1e-12}, "gate2": g2, "gate2_failed": known, "gate3": {"zero": z_old, **g3}}
    say(f"\nGATES\n  1: old shapes, zero seed 0: {pct(g1)} (mark 80): {'pass' if g1 >= 0.80 - 1e-12 else 'FAIL'}")
    for o in OPS:
        say(f"  2: {o:7s} operator clause right without repair, 4 runs {pct(g2[o]['mean4'])} (exact {pct(g2[o]['exact4'])}): {'FAIL, was known' if o in known else 'pass'}")
    for k, v in g3.items():
        say(f"  3: {k:11s} old shapes {pct(v['old'])}, change from zero {100 * v['change']:+.1f}: {'DAMAGE' if v['damage'] else 'ok'}")
    if known and len(known) < 3:
        rest = [o for o in OPS if o not in known]
        R["primary"]["without_known"] = primary(sc, test, ops=rest)["pooled"]
        say(f"  pooled difference without {', '.join(known)}: {row(R['primary']['without_known'])}")

    # over-use
    R["over_use"] = {}
    say("\nOVER-USE: share of answers with an operator that was not asked for (old shapes; all items)")
    for a, d, n in cells:
        rs = runs_of(a, d, n)
        x = float(np.mean([bool(sc[r][i]["added"]) for r in rs for i in old]))
        y = float(np.mean([bool(sc[r][i]["added"]) for r in rs for i in range(len(test))]))
        by = {o: float(np.mean([o in sc[r][i]["added"] for r in rs for i in old])) for o in OPS}
        R["over_use"][f"{a}-d{d}"] = {"old": x, "all": y, "old_by_op": by}
        say(f"  {a + '-d' + str(d):12s} {pct(x)} {pct(y)}   old shapes by operator: " + " ".join(f"{o}{pct(by[o])}" for o in OPS))

    # exploratory
    R["dose_curve"] = {}
    say("\nEXPLORATORY, no tests\nDose curve, whole query right on unseen frames; every seed; examples mixed into a fixed 250-step run")
    for a, d, n in cells:
        rs = runs_of(a, d, n)
        slots = {r: json.load(open(f"{raw}/meta/{r}.json")).get("repair_slots") for r in rs}
        c = {"seeds": [mean([r], unseen) for r in rs], "mean": mean(rs, unseen), "mean_seeds_0_1": mean(rs[:2], unseen),
             "by_op": {o: mean(rs, uo[o]) for o in OPS}, "op_clause": mean(rs, unseen, "op_ok"), "repair_slots": slots}
        R["dose_curve"][f"{a}-d{d}"] = c
        say(f"  {a + '-d' + str(d):12s} mean {pct(c['mean'])}  (seeds 0,1: {pct(c['mean_seeds_0_1'])})  " + " ".join(f"{o}{pct(c['by_op'][o])}" for o in OPS)
            + "  seeds:" + "".join(pct(x) for x in c["seeds"]))
    R["frames"] = {}
    say("Each frame alone: zero | spread d40 | one d40 (whole query; operator clause)")
    s40, o40 = runs_of("spread", 40, 8), runs_of("one", 40, 8)
    for f in dict.fromkeys(t["frame"] for t in test):
        idx = I(lambda t: t["frame"] == f)
        ks = ["ok"] + (["op_ok"] if f in OP_OF else [])
        R["frames"][f] = {k: [mean(x, idx, k) for x in (zeros, s40, o40)] for k in ks}
        say(f"  {f:22s} " + "  ; ".join(" |".join(pct(v) for v in R["frames"][f][k]) for k in ks))
    R["repair_frames"] = {}
    say("Repair frames at dose 40: one-frame arm on its own frame | on the other three | spread arm on all four")
    for o in OPS + ["pooled"]:
        own, oth, spr = [], [], []
        for op in (OPS if o == "pooled" else [o]):
            for s in range(8):
                for i in I(lambda t: t["frame"] in REPAIR[op]):
                    (own if test[i]["frame"] == one_frame(op, s) else oth).append(sc[rname("one", 40, s)][i]["ok"])
                    spr.append(sc[rname("spread", 40, s)][i]["ok"])
        R["repair_frames"][o] = [float(np.mean(x)) for x in (own, oth, spr)]
        say(f"  {o:7s} " + " |".join(pct(x) for x in R["repair_frames"][o]))
    R["combinations"] = {}
    say("Four frame combinations, 2 runs each, unseen frames: one-frame arm | spread arm, same seeds. No claim about a single frame")
    for c in range(4):
        fr = [one_frame(o, c) for o in OPS]
        a, b = [rname("one", 40, s) for s in (c, c + 4)], [rname("spread", 40, s) for s in (c, c + 4)]
        R["combinations"]["+".join(fr)] = {"one": mean(a, unseen), "spread": mean(b, unseen), "one_by_op": {o: mean(a, uo[o]) for o in OPS}, "one_runs": [mean([x], unseen) for x in a]}
        say(f"  {'+'.join(fr):40s} {pct(mean(a, unseen))} |{pct(mean(b, unseen))}   one by operator: " + " ".join(f"{o}{pct(mean([*a], uo[o]))}" for o in OPS))

    fsp = f"{raw}/filesets.json"
    FS = json.load(open(fsp)) if os.path.exists(fsp) else None
    by_tree = {}
    for q, v in (FS or {}).items():
        by_tree.setdefault(tree(q), v)
    look = lambda q: None if FS is None else (FS.get(q) or (by_tree.get(tree(q)) if tree(q) is not None else None))
    R["silent_drop"], R["same_files"] = {}, {}
    say("Wrong answers on unseen frames that are valid queries with the operator missing"
        + ("" if FS else " (valid = my reader accepts it; no filesets.json)") + "; count / wrong answers")
    nolook = 0
    for a, d, n in cells:
        line = f"  {a + '-d' + str(d):12s}"
        for o in OPS + ["pooled"]:
            wrong = [sc[r][i] for r in runs_of(a, d, n) for i in (unseen if o == "pooled" else uo[o]) if not sc[r][i]["ok"]]
            k = 0
            for x in wrong:
                e = look(x["pred"])
                nolook += FS is not None and e is None and x["pred"] != ""
                k += bool(x["missing"] and (e is None or e[0]))
            R["silent_drop"][f"{a}-d{d}/{o}"] = {"missing": k, "wrong": len(wrong)}
            line += f"  {o} {k}/{len(wrong)}" + (f" ={pct(k / len(wrong)).strip()}%" if wrong else "")
        say(line)
    if FS:
        say(f"  answers without a file set entry: {nolook}")
        say("Same full file set as the gold query, unseen frames: share of all | share of wrong answers")
        for r_label, rs in [(f"{a}-d{d}", runs_of(a, d, n)) for a, d, n in cells] + [(b, [b]) for b in BASES]:
            same, sw = [], []
            for r in rs:
                for i in unseen:
                    e, g = look(sc[r][i]["pred"]), look(test[i]["query"])
                    v = bool(e and g and e[0] and g[0] and e[2] == g[2])
                    same.append(v)
                    if not sc[r][i]["ok"]:
                        sw.append(v)
            R["same_files"][r_label] = {"all": float(np.mean(same)), "wrong": float(np.mean(sw)) if sw else None}
            say(f"  {r_label:16s} {pct(np.mean(same))} |{pct(np.mean(sw) if sw else None)}")
        say("File sets cannot show a dropped operator: gold query without its operator has the same files (for 'or': first name only)")
        for o in OPS:
            e = [(look(drop_op(test[i]["query"], o)), look(test[i]["query"])) for i in uo[o]]
            hit = [x[2] == g[2] for x, g in e if x and g and x[0]]
            R["same_files"]["blind_" + o] = {"same": sum(hit), "checked": len(hit), "no_entry": len(e) - len(hit)}
            say(f"  {o:7s} {sum(hit)} of {len(hit)} ({len(e) - len(hit)} without an entry)")
    else:
        say("Same file sets: NOT COMPUTED, raw/filesets.json is not there")

    R["baselines"] = {}
    say("Untuned baselines, one run each, 8 examples in the prompt: unseen | repair frames | old shapes; unseen by operator (operator clause)")
    for b in BASES:
        v = {g: mean([b], I(lambda t: GROUP[t["frame"]] == g)) for g in ("unseen", "repair", "old")}
        v["by_op"] = {o: [mean([b], uo[o]), mean([b], uo[o], "op_ok")] for o in OPS}
        R["baselines"][b] = v
        say(f"  {b:16s} {pct(v['unseen'])} |{pct(v['repair'])} |{pct(v['old'])}   " + " ".join(f"{o}{pct(v['by_op'][o][0])} ({pct(v['by_op'][o][1]).strip()})" for o in OPS))

    # sensitivity
    strict = load_scores(raw, test, names, strict=True)
    off = load_scores(raw, test, names, scorer=official_scorer(root))
    diff_line = sum(a["pred"] != b["pred"] for n in names for a, b in zip(sc[n], strict[n]))
    dis = [(n, test[i]["rid"], sc[n][i]["pred"]) for n in names for i in range(len(test)) if sc[n][i]["ok"] != off[n][i]["ok"]]
    dis_op = [(n, test[i]["rid"], sc[n][i]["pred"]) for n in names for i in range(len(test)) if test[i]["op"] and sc[n][i]["op_ok"] != off[n][i]["op_ok"]]
    S = {"as planned": P["pooled"],
         "without taking off the part counted twice": primary(sc, test, iv=lambda d, f: interval(d, f, overlap=False))["pooled"],
         "item part may go below zero (no floor)": primary(sc, test, iv=lambda d, f: interval(d, f, floor=False))["pooled"],
         "run noise only": primary(sc, test, iv=lambda d, f: interval(d, f, item=False))["pooled"],
         "items as one group, not by frame": primary(sc, test, iv=lambda d, f: interval(d, ["x"] * len(f)))["pooled"],
         "older rule, all 8 seeds as noise": primary(sc, test, iv=lambda d, f: interval_all_seeds(d, f))["pooled"],
         "strict first line": primary(strict, test)["pooled"],
         "scored with the frozen canon.py": primary(off, test)["pooled"]}
    R["sensitivity"] = S
    R["reader_check"] = {"answers_changed_by_strict_first_line": diff_line, "exact_disagreements": dis, "operator_disagreements": dis_op}
    say("\nSENSITIVITY of the pooled primary difference")
    for k, v in S.items():
        say(f"  {k:44s} {row(v)}")
    say(f"  answers that change with the strict first line: {diff_line}; my reader and canon.py disagree on {len(dis)} exact and {len(dis_op)} operator scores")
    for x in (dis + dis_op)[:10]:
        say("    " + " ".join(x))

    # hand check file, if there
    for p in (f"{raw}/hand_check.jsonl", f"{root}/hand_check.jsonl", f"{root}/data/hand_check.jsonl"):
        if os.path.exists(p):
            say(f"\nHAND CHECK: {len(jl(p))} rows in {os.path.relpath(p, root)} (plan: 50). Read the count of disagreements from the reader's notes.")
            break
    else:
        say("\nHAND CHECK: hand_check.jsonl not found")
    return R, L


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--root", default=ROOT)
    a.add_argument("--raw")
    a.add_argument("--out", default=HERE + "/out")
    a = a.parse_args()
    R, L = compute(a.root, a.raw or a.root + "/raw")
    os.makedirs(a.out, exist_ok=True)
    json.dump(clean(R), open(a.out + "/recompute.json", "w"), indent=1)
    open(a.out + "/recompute.txt", "w").write("\n".join(L) + "\n")
    print("\n".join(L))
