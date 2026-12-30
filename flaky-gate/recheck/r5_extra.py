"""Extra numbers. COMPUTED AFTER THE RUN, NOT PLANNED."""
import collections, contextlib, io, math
import numpy as np
from scipy import stats as st
from common import *
with contextlib.redirect_stdout(io.StringIO()):
    import common; _s = common.save; common.save = lambda *a: None  # importing must not write numbers.json again
    import r3_recompute as M; common.save = _s
N = json.loads((OUT / "numbers.json").read_text())
base, ed, kb, ke, X, Y, G, parts, scen = M.base, M.ed, M.kb, M.ke, M.X, M.Y, M.G, M.parts, M.scen
snames = ["/".join(s) for s in scen]; types = [MAN["versions"][e]["type"] for e in EDITS]
o = {"note": "computed after the run, not planned in PROTOCOL.md"}
# a
o["a_temperature0"] = {b: {"gates_blocking_harmless_of_12": N[b]["blocks_harmless"], "blocked_by": {g: [e for e in EDITS if N[b]["versions"][e][g]] for g in M.GN},
    "per_edit_text_changed_vs_result_changed_of_100": {e: [N[b]["versions"][e]["text_changed"], N[b]["versions"][e]["result_changed"]] for e in EDITS},
    "total_of_1200": [N[b]["text_changed_total"], N[b]["result_changed_total"]], "lost_gained_total": [N[b]["lost_total"], N[b]["gained_total"]]} for b in "BC"}
# b
def perm(b, e, seed=1, n=5000):
    nb, (E, r, C) = len(b), e.shape; pool = np.concatenate([b, e.reshape(E * r, C)]).astype(float); obs = parts(b, e)[0].mean(); rng = np.random.default_rng(seed); h = 0
    for _ in range(n):
        z = pool[rng.permutation(len(pool))]; h += parts(z[:nb], z[nb:].reshape(E, r, C))[0].mean() >= obs - 1e-12
    return (h + 1) / (n + 1)
sc = X.mean(0) @ G / 100; o_ = np.argsort(-sc); tot = sc.sum(); cy = Y.mean(0) @ G / 100
b_ = {"X": tot, "top10_scenarios": {snames[i]: [sc[i], sc[i] / tot] for i in o_[:10]}, "scenarios_positive_zero_negative": [int((sc > 1e-12).sum()), int((abs(sc) <= 1e-12).sum()), int((sc < -1e-12).sum())], "sum_positive": sc[sc > 0].sum(), "sum_negative": sc[sc < 0].sum()}
for k in (1, 3, 5):
    keep = G[:, o_[:k]].sum(1) == 0
    b_[f"top{k}"] = {"share_of_X": sc[o_[:k]].sum() / tot, "X_without_mean_of_rest": X[:, keep].mean(), "Y_without": Y[:, keep].mean(), "p_without": perm(base[:, keep], ed[:, :, keep]), "same_scenarios_share_of_Y": cy[o_[:k]].sum() / cy.sum()}
cx = X.mean(0) / 100; oc = np.argsort(-cx); b_["top_conversations"] = {IDS[i]: [cx[i], cx[i] / tot, base[:, i].mean(), ed[:, :, i].mean()] for i in oc[:8]}
b_["top_conversation_share"] = {k: cx[oc[:k]].sum() / tot for k in (1, 3, 5)}
b_["leave_one_edit_out"] = {e: {"X": np.delete(X, i, 0).mean(), "p": perm(base, np.delete(ed, i, 0))} for i, e in enumerate(EDITS)}
b_["edit_share_of_X"] = {e: X[i].sum() / X.sum() for i, e in enumerate(EDITS)}
for t in dict.fromkeys(types):
    k = [i for i, u in enumerate(types) if u != t]; b_.setdefault("leave_type_out", {})[t] = {"X": X[k].mean(), "p": perm(base, ed[k]), "type_share_of_X": X[[i for i in range(12) if i not in k]].sum() / X.sum()}
b_["edit_by_scenario_cells_top"] = [[EDITS[i], snames[j], float(v)] for v, i, j in sorted(((X @ G)[i, j] / 1200 / tot, i, j) for i in range(12) for j in range(50))[::-1][:8]]
o["b_concentration"] = b_
# c mean shift
W = (np.random.default_rng(9)); ws = np.array([np.bincount(W.integers(0, 50, 50), minlength=50) for _ in range(10000)]); we = np.array([np.bincount(W.integers(0, 12, 12), minlength=12) for _ in range(10000)])
def shift(D):  # edits x conversations, in results
    U = D @ G; z = np.einsum("be,es,bs->b", we, U, ws) / 12; return {"mean_shift_points": D.sum(1).mean(), "ci_edits_and_scenarios": list(np.percentile(z, [2.5, 97.5])), "edits_lower_equal_higher": [int((D.sum(1) < -1e-9).sum()), int((abs(D.sum(1)) <= 1e-9).sum()), int((D.sum(1) > 1e-9).sum())],
        "ci_scenarios_only": list(np.percentile(ws @ U.mean(0), [2.5, 97.5]))}
z0 = {b: np.array([M.P(L[e, 1]) - M.P(L["base", 1]) for e in EDITS]) for b, L in (("B", M.B), ("C", M.C))}
o["c_mean_shift"] = {"A": shift(ed.mean(1) - base.mean(0)), "B": shift(z0["B"]), "C": shift(z0["C"])}
o["c_mean_shift"]["C_without_order-6"] = float(np.delete(z0["C"], EDITS.index("order-6"), 0).sum(1).mean()); o["c_mean_shift"]["B_without_block-6"] = float(np.delete(z0["B"], EDITS.index("block-6"), 0).sum(1).mean())
# single edit shifts at 0.7 with scenario interval
o["c_edit_shift_ci_A"] = {e: [float((ed.mean(1) - base.mean(0))[i].sum())] + list(np.percentile(ws @ ((ed.mean(1) - base.mean(0))[i] @ G), [2.5, 97.5])) for i, e in enumerate(EDITS)}
# are the lost conversations at temperature 0 the ones that also flip between base reruns at 0.7?
pb = base.mean(0); lost = collections.Counter(IDS.index(i) for e in EDITS for i in N["B"]["versions"][e]["lost_ids"]); flip = collections.Counter(int(i) for i in np.flatnonzero(z0["B"].any(0)))
o["borderline"] = {"base_07_always_pass_mixed_always_fail": [int((pb == 1).sum()), int(((pb > 0) & (pb < 1)).sum()), int((pb == 0).sum())], "distinct_conversations_lost_B": len(lost), "losses_B": sum(lost.values()), "lost_convs_B": {IDS[i]: [n, float(pb[i])] for i, n in lost.most_common()},
    "distinct_flipped_B": len(flip), "of_them_mixed_at_07": sum(0 < pb[i] < 1 for i in flip), "losses_in_mixed_convs": sum(n for i, n in lost.items() if 0 < pb[i] < 1)}
X_mixed = X[:, (pb > 0) & (pb < 1)].sum() / X.sum(); o["borderline"]["share_of_X_in_conversations_mixed_for_base"] = float(X_mixed)
mx = (base.sum(0) + ed.sum((0, 1))); o["borderline"]["conversations_that_ever_vary_in_30_runs"] = int(((mx > 0) & (mx < 30)).sum())
for b, L in (("B", M.B), ("C", M.C)):
    o["borderline"][f"always_same_over_13_versions_{b}"] = int((~z0[b].any(0)).sum())
# g
s = base.sum(1); pairs = [(i + 1, j + 1) for i in range(6) for j in range(6) if i != j]
g_ = {"base_scores": s.tolist(), "ties_among_15_pairs": sum(s[i] == s[j] for i in range(6) for j in range(i)), "any_drop_note": "over ordered pairs the rate is (1 - share of ties)/2, so it can never exceed 0.5",
      "paired_blocked_pairs_old_new": [[p, [int(((base[p[0]-1] > base[p[1]-1])).sum()), int((base[p[1]-1] > base[p[0]-1]).sum())]] for p, r in zip(pairs, M.rr) if r[1]], "new_critical_pairs": [p for p, r in zip(pairs, M.rr) if r[2]]}
hb = [(i + 1, EDITS[e], r + 1, k) for e in range(12) for i in range(6) for r in range(2) for k in (1,) if M.hh[e, i * 2 + r, k]]; g_["paired_blocked_harmless_baseRun_edit_run"] = hb
cr = collections.Counter(i + 1 for e in range(12) for i in range(6) for r in range(2) if M.hh[e, i * 2 + r, 0]); g_["any_drop_blocks_by_base_run_of_24"] = dict(sorted(cr.items()))
keep = [i for i in range(6) if i != 2]; q = np.array([r for p, r in zip(pairs, M.rr) if 3 not in p]); hx = np.array([M.hh[e, i * 2 + r] for e in range(12) for i in keep for r in range(2)])
g_["without_base_run_3"] = {"reruns": {g: [int(q[:, k].sum()), len(q)] for k, g in enumerate(M.GN)}, "harmless": {g: [int(hx[:, k].sum()), len(hx)] for k, g in enumerate(M.GN)}}
v_ind = N["study_variance_split_recoded"]["rerun_var"]; obs = s.var(ddof=1) / 1e4; ind_b = base.var(0, ddof=1).sum() / 1e4
g_["base_score_spread"] = {"sd_points_observed": 100 * obs ** .5, "sd_points_expected_from_conversations_base_only": 100 * ind_b ** .5, "sd_points_study_uses": 100 * v_ind ** .5}
rng = np.random.default_rng(12); pbar = base.mean(0)   # chance that 6 independent runs with these pass rates spread this much, and have one run this low
sim = (rng.random((20000, 6, 100)) < pbar).sum(2); g_["base_score_spread"]["p_spread_this_large"] = float((sim.var(1, ddof=1) >= s.var(ddof=1)).mean()); g_["base_score_spread"]["p_lowest_run_83_or_less"] = float((sim.min(1) <= 83).mean())
bl = np.empty((4000, 2))
for t in range(4000):
    z = (rng.random((6, 100)) < pbar).astype(int); c = [M.gates(z[i], z[j], z[i] * 0, z[i] * 0) for i in range(6) for j in range(6) if i != j]; bl[t] = np.mean([k[:2] for k in c], 0)
g_["expected_for_true_reruns_simulated"] = {"any_drop_mean": bl[:, 0].mean(), "paired_mean": bl[:, 1].mean(), "paired_share_of_studies_with_4_or_more_of_30": float((bl[:, 1] >= 4 / 30 - 1e-9).mean()), "note": "independent conversations with the base pass rates of block A"}
r3 = np.flatnonzero((base[2] == 0) & (base[[0, 1, 3, 4, 5]].mean(0) >= .8)); g_["run3_fails_where_others_mostly_pass"] = {IDS[i]: float(base[[0, 1, 3, 4, 5], i].mean()) for i in r3}
o["g_gates_07"] = g_
# h
o["h_primary_sensitivity"] = {"p_by_seed_20000": {k: M.perm(k) for k in (2, 3, 11)}, "leave_one_base_run_out": {}}
def boot(b, e, n=10000, seed=5):
    x = parts(b, e)[0] @ G; return list(np.percentile(np.einsum("be,es,bs->b", we, x, ws) / 1200, [2.5, 97.5]))
for i in range(6):
    bb = np.delete(base, i, 0); x, y = parts(bb, ed)[:2]; o["h_primary_sensitivity"]["leave_one_base_run_out"][f"base run {i+1}"] = {"X": x.mean(), "Y": y.mean(), "ci": boot(bb, ed), "p": perm(bb, ed)}
low = []; lowc = []
for sd in range(200):
    rng = np.random.default_rng(1000 + sd); a = rng.multinomial(12, np.ones(12) / 12, 10000); c = rng.multinomial(50, np.ones(50) / 50, 10000); low.append(np.percentile(np.einsum("be,es,bs->b", a, X @ G, c) / 1200, 2.5))
o["h_primary_sensitivity"]["lower_end_over_200_bootstrap_seeds"] = {"min": min(low), "median": float(np.median(low)), "max": max(low), "share_at_or_below_0": float(np.mean(np.array(low) <= 0))}
for nm, w1, w2 in (("scenarios_only", False, True), ("edits_only", True, False)):
    a = we if w1 else np.ones((10000, 12)); c = ws if w2 else np.ones((10000, 50)); z = np.einsum("be,es,bs->b", a, X @ G, c) / 1200; o["h_primary_sensitivity"][f"ci_{nm}"] = list(np.percentile(z, [2.5, 97.5]))
o["h_primary_sensitivity"]["edits_with_X_above_0.005"] = int((X.mean(1) > .005).sum())
o["h_primary_sensitivity"]["X_as_conversations_per_edit"] = 100 * X.mean()
# e: regressions
B = N["B"]["versions"]; R = {}
for b in BAD:
    l = B[b]["lost_ids"]; R[b] = {"lost": l, "gained": B[b]["gained_ids"], "lost_also_lost_by_harmless": {i: [e for e in EDITS if i in B[e]["lost_ids"]] for i in l}, "categories": dict(collections.Counter(i.split("-")[1] for i in l)), "base_07_pass_rate": {i: float(pb[IDS.index(i)]) for i in l}, "failed_check": {}}
    rows = {x["conv"]: x for x in M.B[b, 1]}; R[b]["failed_check"] = {i: rows[i]["result"]["failure"] for i in l}
o["e_regressions_B"] = R
o["d_lost"] = {f"{b} {e}": N[b]["versions"][e]["lost_ids"] for b, e in (("B", "block-6"), ("B", "order-6"), ("C", "order-6"), ("C", "block-2"))}
# invalid JSON and lost, 3B
iv = {}
for e in EDITS:
    bad = {x["conv"] for x in M.C[e, 1] if any(t["parseError"] for t in x["result"]["turns"])}; l = set(N["C"]["versions"][e]["lost_ids"]); iv[e] = {"convs_with_unreadable_reply": len(bad), "failed_among_them": sum(not x["result"]["pass"] for x in M.C[e, 1] if x["conv"] in bad), "lost": len(l), "lost_with_unreadable_reply": len(l & bad)}
o["d_unreadable_3B"] = iv
# conclusion if gate were strict or nominal: smallest net loss that blocks
save("extra_numbers.json", json.loads(json.dumps(o, default=float))); print(json.dumps(o, default=float, indent=1))
