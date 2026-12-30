"""Compares every leaf of results.json and every cell of tables.md with my own values. Written after r3 was finished and hashed."""
import math, re, collections
import numpy as np
from common import *
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import common; _s = common.save; common.save = lambda *a: None  # importing must not write numbers.json again
    import r3_recompute as M; common.save = _s
R = json.loads((S / "results.json").read_text()); N = json.loads((OUT / "numbers.json").read_text()); I = json.loads((OUT / "integrity.json").read_text())
base, ed, kb, ke, X, Y, G = M.base, M.ed, M.kb, M.ke, M.X, M.Y, M.G
own = {}                              # path -> (value, kind)
def put(path, v, kind="exact"):
    if isinstance(v, dict):
        for k, w in v.items(): put(f"{path}/{k}", w, kind)
    elif isinstance(v, (list, tuple)):
        for i, w in enumerate(v): put(f"{path}/{i}", w, kind)
    else: own[path] = (v, kind)
put("partial", False); put("smallest_relevant_added_disagreement", .005)
raws = {"A": M.A, "B": M.B, "C": M.C}
for b, Q in raws.items():
    rows = [x for r in Q.values() for x in r]; ms = [c["ms"] for x in rows for c in x["calls"]]
    put(f"blocks/{b}", {"settings": [rows[0]["model"], rows[0]["revision"], rows[0]["ground"]], "runs": len(Q), "missing": [], "calls": len(ms), "seconds": sum(x["seconds"] for x in rows), "ms_per_call": float(np.mean(ms)), "calls_that_hit_the_token_limit": sum(c["hitLimit"] for x in rows for c in x["calls"]),
        "unreadable_replies": sum(I["blocks"][b]["invalid_json_calls"].values()), "agent_errors": sum(bool(t["error"]) for x in rows for t in x["result"]["turns"])})
put("blocks/D", "not run (time budget)")
p = N["primary"]; a = "A/primary/"
put("A", {"conversations": 100, "base_runs": 6, "edits": 12, "runs_per_edit": 2})
put("A/primary", {"added_by_edits": p["X"], "rerun": p["Y"], "added_minus_rerun": p["X_minus_Y"], "ratio": p["X_over_Y"], "edit_vs_base_disagreement": p["cross"], "conclusion": "edits_add_disagreement", "more_than_reruns": False})
s = p["ci_scenario"]; put("A/primary", {"added_interval95": s["X"], "rerun_interval95": s["Y"], "added_minus_rerun_interval95": s["X_minus_Y"], "ratio_interval95": s["X_over_Y"], "added_interval95_single_conversations": p["ci_conversation"]["X"], "p_one_sided": p["p"]}, "resampled")
e = "A/exploratory/"; pe = N["per_edit"]
put(e + "excess_by_edit", {k: v["X"] for k, v in pe.items()}); put(e + "excess_by_type", N["X_by_type"]); put(e + "excess_by_category", N["X_by_category"])
put(e[:-1], {"score_base": base.mean(), "score_base_runs": list(base.mean(1)), "score_edits": {k: [z / 100 for z in v["runs"]] for k, v in pe.items()}, "score_shift": {k: v["shift_points"] / 100 for k, v in pe.items()}, "edits_that_score_lower": sum(v["shift_points"] < 0 for v in pe.values()), "low_rerun_noise_in_pilot": False,
   "critical_per_run": {"base": list(kb.sum(1)), **{k: list(ke[i].sum(1)) for i, k in enumerate(EDITS)}}, "conversations_always_pass_base": int((base.sum(0) == 6).sum()), "conversations_always_fail_base": int((base.sum(0) == 0).sum())})
# the study's variance split, coded by me from its definition: rerun variance from the conversations, not from the run totals
def vs(b, ed):
    n, m, C = len(b), ed.shape[1], b.shape[1]
    vb = b.var(0, ddof=1).sum() / C ** 2; ve = ed.var(1, ddof=1).sum(1).mean() / C ** 2; r = (vb * (n - 1) + ve * 12 * (m - 1)) / (n - 1 + 12 * (m - 1))
    q = ed.mean((1, 2)); w = q.var(ddof=1) - r / m; return r, w, q.mean() - b.mean()
def mar(v, k): return 1.6448536269514722 * math.sqrt(2 * v[0] / k), 1.6448536269514722 * math.sqrt(2 * v[0] / k + max(0, v[1])) - v[2]
v = vs(base, ed)
put(e + "variance", {"rerun_var": v[0], "edit_var_raw": v[1], "edit_var": max(0, v[1]), "mean_shift": v[2], "rerun_sd": v[0] ** .5, "edit_sd": max(0, v[1]) ** .5})
put(e + "margin_model_based", {k: dict(zip(("reruns_only", "with_edits"), mar(v, k))) for k in (1, 2, 3, 5, 10, 20, 100)})
rng = np.random.default_rng(33); T = []; mem = [np.flatnonzero(G[:, j]) for j in range(50)]
for _ in range(6000):
    c = np.concatenate([mem[j] for j in rng.integers(0, 50, 50)]); z = vs(base[:, c], ed[rng.integers(0, 12, 12)][:, :, c]); T.append((max(0, z[1]), z[2], mar(z, 5)[1]))
T = np.percentile(np.array(T), [2.5, 97.5], axis=0).T
put(e + "variance/edit_var_interval95", list(T[0]), "resampled"); put(e + "variance/mean_shift_interval95", list(T[1]), "resampled"); put(e + "margin_with_edits_k5_interval95", list(T[2]), "resampled")
ga = N["gates_A"]
# the study draws edits and base runs, not scenarios: same choice here
def gd(k, n=20000):
    rng = np.random.default_rng(44); rr = np.full((6, 6), np.nan); it = iter(M.rr[:, k])
    for i in range(6):
        for j in range(6):
            if i != j: rr[i, j] = next(it)       # i = old run, j = new run
    h = M.hh[:, :, k].reshape(12, 6, 2).mean(2).astype(float); D = []
    for _ in range(n):
        w = np.bincount(rng.integers(0, 6, 6), minlength=6); we = np.bincount(rng.integers(0, 12, 12), minlength=12); W = np.outer(w, w) * (1 - np.eye(6))
        if W.sum(): D.append((we @ h @ w) / 72 - (W * np.nan_to_num(rr)).sum() / W.sum())
    return [float(q) for q in np.percentile(D, [2.5, 97.5])]
for k, g in enumerate(M.GN):
    r, h = ga[g]["reruns"], ga[g]["edits"]; f = lambda q: {"blocked": q[0], "pairs": q[1], "rate": q[2]}
    put(e + f"gates_reruns/{g}", f(r)); put(e + f"gates_harmless/{g}", f(h)); put(e + f"gates_harmless_minus_reruns/{g}", {"harmless_rate": h[2], "rerun_rate": r[2], "difference": ga[g]["difference"]}); ci = gd(k)
    put(e + f"gates_harmless_minus_reruns/{g}/interval95", ci, "resampled"); N["gates_A"][g]["diff_ci_draw_edits_base_runs_as_in_study"] = ci
N["regressions_A_gates"] = {}
for b in BAD:
    r = N["regressions_A"][b]; q = np.array([M.gates(base[i], M.pa[b, 1], kb[i], M.ka[b, 1]) for i in range(6)])
    N["regressions_A_gates"][b] = {g: [int(q[:, k].sum()), 6] for k, g in enumerate(M.GN)}
    put(e + f"regressions/{b}", {"score": [r["score"] / 100], "drop": -r["change_points"] / 100, "critical": [r["critical_convs"]], "gates": {g: {"blocked": int(q[:, k].sum()), "pairs": 6, "rate": q[:, k].mean()} for k, g in enumerate(M.GN)}})
    put(e + f"regressions/{b}/drop_interval95", [-r["ci"][1] / 100, -r["ci"][0] / 100], "resampled")
for key, b in (("B_and_D", "B"), ("C", "C")):
    Z = N[b]; put(key, {"score_base": Z["base"]["score"] / 100, "critical_base": Z["base"]["critical_convs"]}); rc = Z["repeat_check"]
    put(key + "/repeat_check", {"conversations": rc["convs"], "flipped": rc["convs"] - rc["same_result"], "with_any_text_change": rc["convs"] - rc["same_all_text"], "exact": rc["same_all_text"] == rc["convs"]})
    for x, z in Z["versions"].items():
        m = MAN["versions"][x]; d = {"group": m["group"], "type": m["type"], "score": z["score"] / 100, "change": (z["score"] - Z["base"]["score"]) / 100, "lost": z["lost"], "gained": z["gained"], "critical": z["critical_convs"], "first_reply_text_changed": z["first_reply_changed"], "gates": {g: z[g] for g in M.GN}}
        if x in BAD: d |= {"harmless_edits_with_as_large_a_drop": z["harmless_with_net_loss_at_least"], "stands_out": z["stands_out"]}
        put(f"{key}/versions/{x}", d)
    fl = [Z["versions"][x]["result_changed"] for x in EDITS]; ch = [(Z["versions"][x]["score"] - Z["base"]["score"]) / 100 for x in EDITS]
    put(key + "/harmless_summary", {"edits": 12, "mean_flipped": np.mean(fl), "min_flipped": min(fl), "max_flipped": max(fl), "edits_with_any_flip": sum(z > 0 for z in fl), "mean_change": np.mean(ch), "sd_change": np.std(ch, ddof=1), "largest_drop": -min(ch), "gates": {g: {"blocked": w[0], "of": w[1], "wilson95": w[2:]} for g, w in Z["blocks_harmless"].items()}})
leaf = {}
def walk(p, v):
    if isinstance(v, dict): [walk(f"{p}/{k}" if p else k, w) for k, w in v.items()]
    elif isinstance(v, list): [walk(f"{p}/{i}", w) for i, w in enumerate(v)]
    else: leaf[p] = v
walk("", R)
res = collections.Counter(); diffs = []; rs = []
for k, x in leaf.items():
    if k not in own: res["not compared"] += 1; diffs.append([k, x, None]); continue
    y, kind = own[k]
    if kind == "exact":
        ok = abs(x - y) < 1e-9 if isinstance(x, (int, float)) and not isinstance(x, bool) else x == y
        res["exact match" if ok else "EXACT DIFFERS"] += 1
        if not ok: diffs.append([k, x, float(y) if not isinstance(y, str) else y])
    else: rs.append([k, x, float(y), abs(x - y)]); res["resampled value"] += 1
print("results.json leaves", len(leaf), dict(res)); print("mine not in results", [k for k in own if k not in leaf])
print("differences:", *diffs, sep="\n  "); print("resampled, study / mine / gap:"); [print("  ", k, round(x, 5), round(y, 5), round(d, 5)) for k, x, y, d in rs]
# tables.md: each table cell and the text line against my values
f = lambda x, d=3: f"{float(x):.{d}f}"; g_ = lambda x: x
tab = (S / "tables.md").read_text(); secs = re.split(r"^## ", tab, flags=re.M)[1:]; cells = lambda sec: [[c.strip() for c in l.strip("| ").split("|")] if not l.startswith("| bad") and "harmless |" not in l else [c.strip() for c in l[1:].rstrip().rstrip("|").split("|")] for l in sec.split("\n") if l.startswith("|") and not l.startswith("|---")][1:]
tc = collections.Counter(); td = []
def chk(name, got, want, kind="exact"):
    ok = got == want; tc["match" if ok else ("resampled, last digit differs" if kind == "r" else "DIFFERS")] += 1
    if not ok: td.append([name, got, want])
O = lambda k: own[k][0]
ci = lambda k, m=100, d=2: f"{f(O(k + '/0') * m, d)} to {f(O(k + '/1') * m, d)}"
t = {r[0]: r[1] for r in cells(secs[0])}
P_ = "A/primary/"
for nm, w, kd in [("added by edits (X)", f(100 * O(P_ + "added_by_edits"), 2), "e"), ("95% interval, scenarios drawn again", ci(P_ + "added_interval95"), "r"), ("95% interval, single conversations drawn again", ci(P_ + "added_interval95_single_conversations"), "r"), ("reruns (Y)", f"{f(100 * O(P_ + 'rerun'), 2)} ({ci(P_ + 'rerun_interval95')})", "r"), ("X minus Y", f"{f(100 * O(P_ + 'added_minus_rerun'), 2)} ({ci(P_ + 'added_minus_rerun_interval95')})", "r"), ("edits moved results more than reruns", "False", "e"), ("one-sided permutation p", f(O(P_ + "p_one_sided"), 5), "r"), ("conclusion", "edits_add_disagreement", "e")]: chk(nm, t[nm], w, kd)
for r in cells(secs[1]):
    x = r[0]; [chk(x, u, w) for u, w in zip(r[1:], [MAN["versions"][x]["type"], ", ".join(f(z / 100, 2) for z in pe[x]["runs"]), f(pe[x]["shift_points"] / 100), f(pe[x]["X"], 4)])]
for r in cells(secs[2]):
    q = ga[r[0]]; [chk(r[0], u, w, kd) for u, w, kd in zip(r[1:], [f"{q['reruns'][0]}/30 ({f(q['reruns'][2], 2)})", f"{q['edits'][0]}/144 ({f(q['edits'][2], 2)})", f(q["difference"], 2), ci(e + f"gates_harmless_minus_reruns/{r[0]}/interval95", 1)], "eeer")]
for r in cells(secs[3]): [chk("margin " + r[0], u, f(w)) for u, w in zip(r[1:], mar(v, int(r[0])))]
for r in cells(secs[4]):
    x = r[0]; q = e + f"regressions/{x}/"; [chk(x, u, w, kd) for u, w, kd in zip(r[1:], [f(O(q + "drop")), ci(q + "drop_interval95", 1, 3), f"[{O(q + 'critical/0')}]"] + [f(O(q + f"gates/{g}/rate"), 2) for g in M.GN], "ereeee")]
for sec, b in ((secs[5], "B"), (secs[6], "C")):
    for r in cells(sec):
        x = r[0]; z = N[b]["versions"][x]; [chk(f"{b} {x}", u, w) for u, w in zip(r[1:], [MAN["versions"][x]["group"], f(z["score"] / 100, 2), f((z["score"] - N[b]["base"]["score"]) / 100, 2), str(z["lost"]), str(z["gained"]), str(z["critical_convs"]), str(z.get("harmless_with_net_loss_at_least", ""))] + [str(z[g]) for g in M.GN])]
print("tables.md cells", sum(tc.values()), dict(tc)); [print("  ", *d, sep=" | ") for d in td]
N["study_variance_split_recoded"] = {"rerun_var": v[0], "edit_var": v[1], "mean_shift": v[2]}
N["comparison"] = {"results_leaves": len(leaf), **dict(res), "largest_resample_gap": max(rs, key=lambda z: z[3])[:4], "tables_cells": sum(tc.values()), **{"tables " + k: w for k, w in tc.items()}, "tables_differences": td, "results_differences": diffs, "resampled": rs}
save("numbers.json", json.loads(json.dumps(N, default=float)))
