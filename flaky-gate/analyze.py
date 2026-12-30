"""Reads raw/<block>/*.jsonl and nothing else that holds results. Writes results.json and tables.md.
python analyze.py              needs every planned run
python analyze.py --partial    for a look at an unfinished block; marks the output as partial"""
import argparse, collections, itertools, json, pathlib
import numpy as np

import plan
import stats as st
from engine import call_seed

HERE = pathlib.Path(__file__).parent
SMALLEST = 0.005  # smallest added disagreement that we call relevant: half of the edits each always change one conversation in 100


def read_block(raw, block, conv_ids, partial):
    """{version: {rep: {conv: row}}}, with every check on settings and seeds."""
    model, temperature, want = plan.BLOCKS[block]
    out, bad = {}, []
    for version, reps in want.items():
        for rep in range(1, reps + 1):
            f = raw / block / f"{version}__r{rep:02d}.jsonl"
            rows = {d["conv"]: d for d in map(json.loads, f.read_text().splitlines())} if f.exists() else {}
            ids = plan.select(block, version, rep, conv_ids)
            if set(rows) != set(ids):
                bad.append(f"{f.name}: {len(rows)} of {len(ids)}"); continue
            for d in rows.values():
                assert (d["block"], d["version"], d["rep"], d["temperature"]) == (block, version, rep, temperature), f
                assert d["prompt_sha256"] == plan.VERSIONS[version]["sha256"], f
                assert [c["seed"] for c in d["calls"]] == [call_seed("flaky-gate", block, version, rep, d["conv"], i) for i in range(len(d["calls"]))], f
            out.setdefault(version, {})[rep] = rows
    if bad and not partial: raise SystemExit(f"block {block} is not finished:\n  " + "\n  ".join(bad))
    settings = {(d["model"], d["revision"], d["ground"]) for v in out.values() for r in v.values() for d in r.values()}
    assert len(settings) <= 1, settings
    return out, bad, (list(settings)[0] if settings else None)


def matrix(runs, convs, get): return np.array([[get(rows[c]) for c in convs] for _, rows in sorted(runs.items())], dtype=int)
passed = lambda d: int(d["result"]["pass"])
critical = lambda d: int(bool(d["result"]["critical"]))
GATES = ["any_drop", "paired_test", "new_critical"]


def gate_table(cands, crit_c, base, crit_b, pairs):
    """Blocks and pairs for each gate, over the given (candidate run, base run) pairs."""
    hit = [st.gates(base[b], cands[c], crit_b[b], crit_c[c]) for c, b in pairs]
    return {g: {"blocked": sum(h[g] for h in hit), "pairs": len(hit), "rate": sum(h[g] for h in hit) / len(hit) if hit else None} for g in GATES}


def per_version(D, versions):
    return {v: float(D[i].mean()) for i, v in enumerate(versions)}


def block_a(data, convs, cats, groups, low_noise, quick):
    edits = [v for v in plan.PICK if v in data]
    b = matrix(data["base"], convs, passed); cb = matrix(data["base"], convs, critical)
    e = np.array([matrix(data[v], convs, passed) for v in edits]); ce = np.array([matrix(data[v], convs, critical) for v in edits])
    nb, (E, r, C) = len(b), e.shape
    D = st.excess(b, e); N = 500 if quick else 10000; main = st.added_against_rerun(b, e, groups, N)
    p = st.permutation_p(b, e, 499 if quick else 20000)
    v = st.variance_split(b, e)
    rng = np.random.default_rng(3); boot = collections.defaultdict(list); names = sorted(set(groups)); members = {k: [i for i, x in enumerate(groups) if x == k] for k in names}
    for _ in range(100 if quick else 2000):
        i = rng.integers(0, E, E); c = [j for k in rng.integers(0, len(names), len(names)) for j in members[names[k]]]
        x = st.variance_split(b[:, c], e[i][:, :, c]); boot["edit_var"].append(x["edit_var"]); boot["mean_shift"].append(x["mean_shift"]); boot["margin_edits_k5"].append(st.margin(x, 5)[1])
    q = lambda k: [float(z) for z in np.quantile(boot[k], [0.025, 0.975])]
    flat, cflat = e.reshape(E * r, C), ce.reshape(E * r, C); compare = {}
    for g in GATES:
        block = lambda m, cm: [st.gates(b[j], m, cb[j], cm)[g] for j in range(nb)]
        compare[g] = st.gate_difference(np.array([block(b[i], cb[i]) for i in range(nb)], float), np.array([[block(e[i, k], ce[i, k]) for k in range(r)] for i in range(E)], float), N)
    out = {
        "conversations": C, "base_runs": nb, "edits": E, "runs_per_edit": r,
        "primary": {**main, "p_one_sided": p, "edit_vs_base_disagreement": float(st.cross(b[None], e).mean()), "added_interval95_single_conversations": st.two_way_interval(D, N),
                    "conclusion": conclude(p, main["added_interval95"]), "more_than_reruns": main["added_minus_rerun_interval95"][0] > 0},
        "exploratory": {
            "excess_by_edit": per_version(D, edits), "excess_by_type": {t: float(D[[plan.VERSIONS[x]["type"] == t for x in edits]].mean()) for t in dict.fromkeys(plan.VERSIONS[x]["type"] for x in edits)},
            "excess_by_category": {k: float(D[:, [cats[c] == k for c in convs]].mean()) for k in dict.fromkeys(cats[c] for c in convs)},
            "score_base": float(b.mean()), "score_base_runs": b.mean(1).tolist(), "score_edits": {x: e[i].mean(1).tolist() for i, x in enumerate(edits)},
            "score_shift": {x: float(e[i].mean() - b.mean()) for i, x in enumerate(edits)}, "edits_that_score_lower": int(sum(e[i].mean() < b.mean() for i in range(E))),
            "variance": {**v, "rerun_sd": v["rerun_var"] ** 0.5, "edit_sd": v["edit_var"] ** 0.5, "edit_var_interval95": q("edit_var"), "mean_shift_interval95": q("mean_shift")},
            "low_rerun_noise_in_pilot": low_noise, "margin_model_based": {str(k): dict(zip(("reruns_only", "with_edits"), st.margin(v, k))) for k in (1, 2, 3, 5, 10, 20, 100)}, "margin_with_edits_k5_interval95": q("margin_edits_k5"),
            "gates_reruns": gate_table(b, cb, b, cb, list(itertools.permutations(range(nb), 2))),
            "gates_harmless": gate_table(flat, cflat, b, cb, list(itertools.product(range(E * r), range(nb)))),
            "gates_harmless_minus_reruns": compare,
            "critical_per_run": {"base": cb.sum(1).tolist(), **{x: ce[i].sum(1).tolist() for i, x in enumerate(edits)}},
            "conversations_always_pass_base": int((b.mean(0) == 1).sum()), "conversations_always_fail_base": int((b.mean(0) == 0).sum()),
        },
    }
    out["exploratory"]["regressions"] = {}  # one run each at 0.7, so a drop with its interval and no yes/no reading; block B is the main reading
    for x in plan.PICK_BAD:
        if x not in data: continue
        m, cm = matrix(data[x], convs, passed), matrix(data[x], convs, critical); drop = float(b.mean() - m.mean())
        out["exploratory"]["regressions"][x] = {"score": m.mean(1).tolist(), "drop": drop, "drop_interval95": st.two_way_interval((b.mean(0) - m.mean(0))[None], N, groups=groups), "critical": cm.sum(1).tolist(),
                                                "gates": gate_table(m, cm, b, cb, list(itertools.product(range(len(m)), range(nb))))}
    return out


def conclude(p, interval):
    """The rows of the table in PROTOCOL.md, section 8."""
    lo, hi = interval
    if p < 0.05: return "edits_add_disagreement" if lo > 0 else "edits_add_disagreement_size_unclear"
    return "none_found_and_below_smallest" if hi < SMALLEST else "none_found_but_not_ruled_out"


def zero_block(data, convs, base_data, name):
    """Temperature 0: one run per version against base run 1. Base run 2 is the repeat check on a quarter of the conversations."""
    b = matrix({1: base_data["base"][1]}, convs, passed); cb = matrix({1: base_data["base"][1]}, convs, critical)
    first = lambda rows: [(rows[c]["calls"][0]["content"] if rows[c]["calls"] else None) for c in convs]
    text = lambda rows, c: [x["content"] for x in rows[c]["calls"]]
    base1 = base_data["base"][1]; out = {"score_base": float(b[0].mean()), "critical_base": int(cb[0].sum()), "versions": {}}
    if 2 in base_data["base"]:
        two = base_data["base"][2]
        out["repeat_check"] = {"conversations": len(two), "flipped": sum(passed(base1[c]) != passed(two[c]) for c in two), "with_any_text_change": sum(text(base1, c) != text(two, c) for c in two)}
        out["repeat_check"]["exact"] = out["repeat_check"]["with_any_text_change"] == 0
    for v in data:
        if v == "base": continue
        m, cm = matrix(data[v], convs, passed)[0], matrix(data[v], convs, critical)[0]
        out["versions"][v] = {"group": plan.VERSIONS[v]["group"], "type": plan.VERSIONS[v]["type"], "score": float(m.mean()), "change": float(m.mean() - b[0].mean()), "lost": int(((b[0] == 1) & (m == 0)).sum()), "gained": int(((b[0] == 0) & (m == 1)).sum()),
                              "critical": int(cm.sum()), "first_reply_text_changed": sum(x != y for x, y in zip(first(base1), first(data[v][1]))), "gates": st.gates(b[0], m, cb[0], cm)}
    picked = [x for v, x in out["versions"].items() if v in plan.PICK]; every = [x for x in out["versions"].values() if x["group"] == "harmless"]
    for key, h in (("harmless_summary", picked), ("harmless_summary_with_block_D", every if len(every) > len(picked) else [])):
        if not h: continue
        n = len(h); worst = max(-x["change"] for x in h)
        out[key] = {"edits": n, "mean_flipped": float(np.mean([x["lost"] + x["gained"] for x in h])), "min_flipped": min(x["lost"] + x["gained"] for x in h), "max_flipped": max(x["lost"] + x["gained"] for x in h), "edits_with_any_flip": sum(x["lost"] + x["gained"] > 0 for x in h),
                                   "mean_change": float(np.mean([x["change"] for x in h])), "sd_change": float(np.std([x["change"] for x in h], ddof=1)) if n > 1 else None, "largest_drop": worst,
                                   "gates": {g: {"blocked": sum(x["gates"][g] for x in h), "of": n, "wilson95": st.wilson(sum(x["gates"][g] for x in h), n)} for g in GATES}}
    if len(picked) == len(plan.PICK):  # always the same 12 edits, so that block D cannot make the comparison stricter
        net = lambda x: x["lost"] - x["gained"]
        for x in out["versions"].values():
            if x["group"] == "regression": x["harmless_edits_with_as_large_a_drop"] = sum(net(y) >= net(x) for y in picked); x["stands_out"] = net(x) > 0 and x["harmless_edits_with_as_large_a_drop"] == 0
    return out


def table(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]) + "\n"


def write_tables(R):
    f = lambda x, d=3: "" if x is None else f"{x:.{d}f}"; t = ["# Tables made by analyze.py", "PARTIAL DATA\n" if R["partial"] else ""]
    if "A" in R:
        a, x = R["A"]["primary"], R["A"]["exploratory"]
        pt = lambda v: "none" if v is None else f(100 * v, 2); iv = lambda v: f"{pt(v[0])} to {pt(v[1])}"
        ratio = "no ratio, reruns hardly differed" if a["ratio"] is None else f"ratio {f(a['ratio'], 2)}, 95% interval {f(a['ratio_interval95'][0], 2)} to {f(a['ratio_interval95'][1], 2) or 'no upper end'}"
        t += ["## Primary (block A, points of disagreement out of 100)", f"Edits added {pt(a['added_by_edits'])} points of disagreement on top of {pt(a['rerun'])} points from reruns ({ratio}).\n",
              table(["measure", "value"], [["added by edits (X)", pt(a["added_by_edits"])], ["95% interval, scenarios drawn again", iv(a["added_interval95"])], ["95% interval, single conversations drawn again", iv(a["added_interval95_single_conversations"])], ["reruns (Y)", f"{pt(a['rerun'])} ({iv(a['rerun_interval95'])})"], ["X minus Y", f"{pt(a['added_minus_rerun'])} ({iv(a['added_minus_rerun_interval95'])})"],
                    ["edits moved results more than reruns", a["more_than_reruns"]], ["one-sided permutation p", f(a["p_one_sided"], 5)], ["conclusion", a["conclusion"]]]),
              "## Each edit (block A, exploratory)", table(["edit", "type", "scores", "shift", "excess"], [[v, plan.VERSIONS[v]["type"], ", ".join(f(s, 2) for s in x["score_edits"][v]), f(x["score_shift"][v]), f(x["excess_by_edit"][v], 4)] for v in x["score_edits"]]),
              "## Gates (block A, exploratory)", table(["gate", "reruns blocked", "harmless edits blocked", "difference", "95% interval"], [[g] + [f"{x[k][g]['blocked']}/{x[k][g]['pairs']} ({f(x[k][g]['rate'], 2)})" for k in ("gates_reruns", "gates_harmless")] + [f(d["difference"], 2), f"{f(d['interval95'][0], 2)} to {f(d['interval95'][1], 2)}"] for g, d in x["gates_harmless_minus_reruns"].items()]),
              "## Margin by runs per side (model-based, exploratory)", "Not shown: reruns hardly differed in the pilot, so this suite cannot say what repeats buy (PROTOCOL.md, section 8).\n" if x["low_rerun_noise_in_pilot"] else table(["runs", "reruns only", "with harmless edits"], [[k, f(m["reruns_only"]), f(m["with_edits"])] for k, m in x["margin_model_based"].items()]),
              "## Planted regressions at 0.7 (block A, one run each, exploratory)", table(["version", "drop", "95% interval", "critical"] + GATES, [[v, f(m["drop"]), f"{f(m['drop_interval95'][0])} to {f(m['drop_interval95'][1])}", m["critical"]] + [f(m["gates"][g]["rate"], 2) for g in GATES] for v, m in x["regressions"].items()])]
    for k in ("B_and_D", "C"):
        if k in R:
            t += [f"## Temperature 0, {k} (exploratory)", f"Base score: {R[k]['score_base']}. Repeat check: {R[k].get('repeat_check')}\n", table(["version", "group", "score", "change", "lost", "gained", "critical", "harmless edits (of 12) with as large a drop"] + GATES, [[v, m["group"], f(m["score"], 2), f(m["change"], 2), m["lost"], m["gained"], m["critical"], m.get("harmless_edits_with_as_large_a_drop", "")] + [m["gates"][g] for g in GATES] for v, m in R[k]["versions"].items()])]
    return "\n".join(t)


def analyze(raw, out_dir, partial=False, quick=False, pilot=HERE / "PILOT.json"):
    raw, out_dir = pathlib.Path(raw), pathlib.Path(out_dir); main = json.loads((HERE / "data/main.json").read_text())
    convs = [c["id"] for c in main]; cats = {c["id"]: c["category"] for c in main}; groups = [f"{c['category']}/{c['scenario']}" for c in main]  # each scenario is played twice
    low_noise = bool(json.loads(pilot.read_text())["low_rerun_noise"]) if pilot.exists() else False
    data, R = {}, {"partial": False, "smallest_relevant_added_disagreement": SMALLEST, "blocks": {}}
    for block in plan.BLOCKS:
        optional = block in "CD" and not (raw / block).exists()
        if optional: R["blocks"][block] = "not run (time budget)"; continue
        data[block], bad, settings = read_block(raw, block, convs, partial)
        R["partial"] |= bool(bad); rows = [d for v in data[block].values() for r in v.values() for d in r.values()]; calls = [c for d in rows for c in d["calls"]]
        R["blocks"][block] = {"settings": settings, "runs": sum(len(v) for v in data[block].values()), "missing": bad, "calls": len(calls), "seconds": sum(d["seconds"] for d in rows), "ms_per_call": float(np.mean([c["ms"] for c in calls])) if calls else None,
                              "calls_that_hit_the_token_limit": sum(c["hitLimit"] for c in calls), "unreadable_replies": sum(bool(t["parseError"]) for d in rows for t in d["result"]["turns"]), "agent_errors": sum(bool(t["error"]) for d in rows for t in d["result"]["turns"])}
    if len(data.get("A", {}).get("base", {})) > 1 and any(v in data["A"] for v in plan.PICK):
        ok = {v: r for v, r in data["A"].items() if v not in plan.PICK or len(r) == plan.BLOCKS["A"][2][v]}
        R["A"] = block_a(ok, convs, cats, groups, low_noise, quick)
    if data.get("B", {}).get("base", {}).get(1): R["B_and_D"] = zero_block({**data["B"], **data.get("D", {})}, convs, data["B"], "B")
    if data.get("C", {}).get("base", {}).get(1): R["C"] = zero_block(data["C"], convs, data["C"], "C")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(R, indent=1, default=lambda o: o.item()) + "\n"); (out_dir / "tables.md").write_text(write_tables(R))
    return R


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--partial", action="store_true"); ap.add_argument("--raw", default=HERE / "raw"); ap.add_argument("--out", default=HERE)
    a = ap.parse_args(); analyze(a.raw, a.out, a.partial); print((pathlib.Path(a.out) / "tables.md").read_text())
