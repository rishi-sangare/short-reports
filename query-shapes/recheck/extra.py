"""COMPUTED AFTER THE RUN, NOT PLANNED. Numbers beside the plan. They cannot replace the primary result, and no tests are attached.
What is counted here, and how, was fixed before the results existed (see BLIND_HASHES.txt).
  python extra.py [--root DIR] [--raw DIR] [--out DIR]"""
import argparse
from rc import *

TITLE = "COMPUTED AFTER THE RUN, NOT PLANNED"
# parts of each frame: what is searched for, and the clauses beside the operator
PARTS = {"or_dir_repo": "names dir repo", "or_repo": "names repo", "or_file_repo": "names infile repo", "or_bare": "names",
         "or_U_symsym_repo": "symnames repo", "or_U_three_repo": "threenames repo", "or_U_symsym_dir_repo": "symnames dir repo",
         "nt_err": "err", "nt_term_repo": "term repo", "nt_sym_repo": "sym repo", "nt_term_dir_repo": "term dir repo",
         "nt_U_sym_dir_repo": "sym dir repo", "nt_U_gomethod_repo": "gometh repo", "nt_U_err_repo": "err repo",
         "la_sym": "sym", "la_term": "term", "la_err": "err", "la_term_dir": "term dir",
         "la_U_fname": "fname", "la_U_gomethod": "gometh", "la_U_err_repo": "err repo"}


def distance(a, b):
    return len(set(PARTS[a].split()) ^ set(PARTS[b].split()))


def closest():
    """For each operator the repair frame with the fewest different parts, summed over its three unseen frames."""
    out = {}
    for o in OPS:
        d = {f: sum(distance(f, u) for u in UNSEEN[o]) for f in REPAIR[o]}
        best = [f for f in d if d[f] == min(d.values())]
        assert len(best) == 1, d
        out[o] = (best[0], d)
    return out


ERR = ["broken query", "operator missing, rest right", "operator missing, rest wrong", "operator there but wrong, rest right", "operator there but wrong, rest wrong",
       "operator right, a clause is missing", "operator right, a clause is added", "operator right, a clause is changed"]


def err_kind(x, gold, op):
    if not x["valid"]:
        return 0
    if x["op_ok"]:
        p, g = tops(tree(x["pred"])), tops(tree(gold))
        return 5 if p < g else 6 if p > g else 7
    return (1 if x["kind"] == 2 else 2) if x["missing"] else (3 if x["kind"] == 2 else 4)


def compute(root, raw):
    test = load_ready(raw, root)
    sc = load_scores(raw, test, [rname(*r) for r in plan()])
    unseen = [i for i, t in enumerate(test) if GROUP[t["frame"]] == "unseen"]
    uo = {o: [i for i in unseen if test[i]["op"] == o] for o in OPS}
    fr = lambda idx: [test[i]["frame"] for i in idx]
    sp, on = [[rname(a, 40, s) for s in range(8)] for a in ("spread", "one")]
    dd = lambda idx, key="ok": arr(sc, sp, idx, key) - arr(sc, on, idx, key)
    R, L = {"mark": TITLE}, [TITLE, "Dose 40, unseen frames, spread minus one-frame, points, unless said otherwise.", ""]
    say = L.append

    R["by_seed"] = {}
    say("1. By seed and operator, whole query (operator clause)")
    for s in range(8):
        r = {o: [dd(uo[o])[s].mean(), dd(uo[o], "op_ok")[s].mean()] for o in OPS}
        r["pooled"] = [dd(unseen)[s].mean(), dd(unseen, "op_ok")[s].mean()]
        R["by_seed"][s] = r
        say(f"  seed {s}  " + "  ".join(f"{k} {100 * v[0]:+6.1f} ({100 * v[1]:+6.1f})" for k, v in r.items()))

    say("\n2. Does one repair frame carry the gain? Closest frame = fewest different parts, fixed before the results")
    R["closest_frame"] = {}
    tot = collections.defaultdict(list)
    for o in OPS:
        f, d = closest()[o][0], closest()[o][1]
        a_s, a_o = arr(sc, sp, uo[o]).mean(1), arr(sc, on, uo[o]).mean(1)
        by = {g: float(np.mean([a_o[s] for s in range(8) if one_frame(o, s) == g])) for g in REPAIR[o]}
        sby = {g: float(np.mean([a_s[s] for s in range(8) if one_frame(o, s) == g])) for g in REPAIR[o]}
        near, far = by[f], float(np.mean([by[g] for g in by if g != f]))
        r = {"closest": f, "distances": d, "one_by_frame": by, "spread_same_seeds": sby, "one_closest": near, "one_other_three": far, "spread": float(a_s.mean()),
             "best_frame_after_looking": max(by, key=by.get), "best_after_looking": max(by.values())}
        R["closest_frame"][o] = r
        tot["near"].append(near), tot["far"].append(far), tot["spread"].append(r["spread"]), tot["best"].append(r["best_after_looking"])
        say(f"  {o:7s} closest {f:16s} one-frame with it {pct(near)} | one-frame with the other three {pct(far)} | spread, 8 seeds {pct(r['spread'])}")
        say("          one-frame by its frame: " + "  ".join(f"{g}{pct(v)} (distance {d[g]})" for g, v in by.items()))
        say(f"          best single frame, picked after looking, so too kind to it: {r['best_frame_after_looking']} {pct(r['best_after_looking'])}")
    t = {k: float(np.mean(v)) for k, v in tot.items()}
    R["closest_frame"]["mean_of_operators"] = {**t, "spread_minus_closest": t["spread"] - t["near"], "spread_minus_others": t["spread"] - t["far"]}
    say(f"  mean of the operators: spread minus closest {100 * (t['spread'] - t['near']):+.1f}, spread minus the other three {100 * (t['spread'] - t['far']):+.1f}, spread minus best picked after looking {100 * (t['spread'] - t['best']):+.1f}")
    say("  Reading: if the first number is near 0 and the second is large, one helpful frame is enough to explain the gain.")
    say("  2 runs for each frame, and the operators turn together, so this is a hint and no proof.")
    say("  each unseen frame: one-frame arm by its repair frame (distance)")
    R["unseen_by_repair_frame"] = {}
    for o in OPS:
        for u in UNSEEN[o]:
            idx = [i for i in uo[o] if test[i]["frame"] == u]
            v = arr(sc, on, idx).mean(1)
            r = {g: float(np.mean([v[s] for s in range(8) if one_frame(o, s) == g])) for g in REPAIR[o]}
            R["unseen_by_repair_frame"][u] = {**r, "spread": float(arr(sc, sp, idx).mean())}
            say(f"    {u:22s} " + "  ".join(f"{g}{pct(x)} ({distance(g, u)})" for g, x in r.items()) + f"  | spread {pct(arr(sc, sp, idx).mean())}")

    say("\n3. Leave one out, pooled difference")
    R["leave_out"] = {}
    for o in OPS:
        idx = [i for i in unseen if test[i]["op"] != o]
        R["leave_out"]["operator " + o] = r = interval(dd(idx), fr(idx))
        say(f"  without {o:20s} {row(r)}")
    for u in dict.fromkeys(fr(unseen)):
        idx = [i for i in unseen if test[i]["frame"] != u]
        R["leave_out"]["frame " + u] = r = interval(dd(idx), fr(idx))
        say(f"  without {u:20s} {row(r)}")
    for c in range(4):
        keep = [s for s in range(8) if s % 4 != c]
        R["leave_out"][f"seeds {c},{c + 4}"] = r = interval(dd(unseen)[keep], fr(unseen), pairs=((0, 3), (1, 4), (2, 5)))
        say(f"  without seeds {c} and {c + 4:<9d} {row(r)}  (3 pairs, 3 degrees of freedom)")
    for s in range(8):
        x = float(np.delete(dd(unseen).mean(1), s).mean())
        R["leave_out"][f"seed {s}"] = {"diff": x}
        say(f"  without seed {s}: {100 * x:+.1f}  (no interval, its pair is broken)")

    say("\n4. Kinds of wrong answer, unseen frames, counts")
    R["wrong_kinds"] = {"names": ERR}
    for a, d, n in [("zero", 0, 4), ("spread", 40, 8), ("one", 40, 8)]:
        for o in OPS:
            c = collections.Counter(err_kind(sc[rname(a, d, s)][i], test[i]["query"], o) for s in range(n) for i in uo[o] if not sc[rname(a, d, s)][i]["ok"])
            R["wrong_kinds"][f"{a}-d{d}/{o}"] = [c[k] for k in range(len(ERR))]
            say(f"  {a}-d{d} {o}: {sum(c.values())} wrong of {n * len(uo[o])}: " + "; ".join(f"{ERR[k]} {v}" for k, v in c.most_common()))
    top_or = {a: sum(tree(sc[r][i]["pred"]) is not None and tree(sc[r][i]["pred"])[0] == "or" and not sc[r][i]["ok"] for r in ns for i in uo["or"]) for a, ns in (("spread", sp), ("one", on))}
    R["wrong_kinds"]["top_level_or"] = top_or
    say(f"  'or' written without its brackets, so that another clause binds to one name: spread {top_or['spread']}, one-frame {top_or['one']}")

    say("\n5. Items: how often both arms agree")
    a, b = arr(sc, sp, unseen), arr(sc, on, unseen)
    R["agree"] = {"both": float((a * b).mean()), "only_spread": float((a * (1 - b)).mean()), "only_one": float(((1 - a) * b).mean()), "none": float(((1 - a) * (1 - b)).mean())}
    say("  " + "  ".join(f"{k}{pct(v)}" for k, v in R["agree"].items()))
    return R, L


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--root", default=ROOT)
    a.add_argument("--raw")
    a.add_argument("--out", default=HERE + "/out")
    a = a.parse_args()
    R, L = compute(a.root, a.raw or a.root + "/raw")
    os.makedirs(a.out, exist_ok=True)
    json.dump(clean(R), open(a.out + "/extra.json", "w"), indent=1)
    open(a.out + "/extra.txt", "w").write("\n".join(L) + "\n")
    print("\n".join(L))
