"""Own calculation of all planned numbers, written from PROTOCOL.md before opening analyze.py, stats.py, results.json or tables.md."""
import collections, math
import numpy as np
from scipy import stats as st
from common import *
A, B, C = load("A"), load("B"), load("C")
P = lambda rows: np.array([x["result"]["pass"] for x in rows], int)
K = lambda rows: np.array([bool(x["result"]["critical"]) for x in rows], int)
pa, ka = {k: P(v) for k, v in A.items()}, {k: K(v) for k, v in A.items()}
base = np.array([pa["base", r] for r in range(1, 7)]); ed = np.array([[pa[e, 1], pa[e, 2]] for e in EDITS])  # 12,2,100
kb = np.array([ka["base", r] for r in range(1, 7)]); ke = np.array([[ka[e, 1], ka[e, 2]] for e in EDITS])
o = {"scores_A": {f"{v}/{r}": int(x.sum()) for (v, r), x in pa.items()}}
o["critical_convs_A"] = {f"{v}/{r}": int(x.sum()) for (v, r), x in ka.items()}
def parts(base, ed):
    n = len(base); b = base.sum(0); bb = 2 * b * (n - b) / (n * (n - 1)); m = ed.shape[1]
    s = ed.sum(1); ee = 2 * s * (m - s) / (m * (m - 1)); p, q = b / n, s / m
    cross = p * (1 - q) + q * (1 - p); Y = (bb + ee) / 2
    return cross - Y, Y, bb, ee, cross            # edits x conversations
X, Y, bb, ee, cross = parts(base, ed)
scen = {}; si = np.array([scen.setdefault(s, len(scen)) for s in SCEN]); G = np.eye(50)[si]  # 100x50
def boot(units, N=10000, seed=20):
    rng = np.random.default_rng(seed); k = units.shape[1]
    XU, YU = X @ units, Y @ units; nU = units.sum(0); x = np.empty(N); y = np.empty(N)
    for i in range(N):
        we = np.bincount(rng.integers(0, 12, 12), minlength=12); wu = np.bincount(rng.integers(0, k, k), minlength=k)
        d = 12 * (wu @ nU); x[i] = we @ XU @ wu / d; y[i] = we @ YU @ wu / d
    ci = lambda z: [float(v) for v in np.percentile(z, [2.5, 97.5])]
    return {"X": ci(x), "Y": ci(y), "X_minus_Y": ci(x - y), "X_over_Y": ci(x[y > 0] / y[y > 0]), "share_Y_zero": float((y == 0).mean()), "share_X_le_0": float((x <= 0).mean())}
o["primary"] = {"X": X.mean(), "Y": Y.mean(), "X_minus_Y": X.mean() - Y.mean(), "X_over_Y": X.mean() / Y.mean(), "cross": cross.mean(), "base_base": bb.mean(), "edit_edit": ee.mean(),
                "ci_scenario": boot(G), "ci_conversation": boot(np.eye(100))}
allr = np.concatenate([base, ed.reshape(24, 100)])
def perm(seed, N=20000):
    rng = np.random.default_rng(seed); obs = X.mean(); hit = 0
    for _ in range(N):
        z = allr[rng.permutation(30)]; hit += parts(z[:6], z[6:].reshape(12, 2, 100))[0].mean() >= obs - 1e-12
    return (hit + 1) / (N + 1)
o["primary"]["p"] = perm(1)
bm = base.sum(1).mean()
o["per_edit"] = {e: {"runs": [int(v) for v in ed[i].sum(1)], "shift_points": float(ed[i].sum(1).mean() - bm), "X": float(X[i].mean()), "Y": float(Y[i].mean()), "cross": float(cross[i].mean()), "edit_edit": float(ee[i].mean())} for i, e in enumerate(EDITS)}
types = {e: MAN["versions"][e]["type"] for e in EDITS}
o["X_by_type"] = {t: float(np.mean([X[i].mean() for i, e in enumerate(EDITS) if types[e] == t])) for t in dict.fromkeys(types.values())}
cats = [c["category"] for c in MAIN]; o["X_by_category"] = {c: float(X[:, [i for i, z in enumerate(cats) if z == c]].mean()) for c in dict.fromkeys(cats)}
o["Y_by_category"] = {c: float(Y[:, [i for i, z in enumerate(cats) if z == c]].mean()) for c in dict.fromkeys(cats)}
o["base_pass_by_category"] = {c: float(base[:, [i for i, z in enumerate(cats) if z == c]].mean()) for c in dict.fromkeys(cats)}
# gates
binp = np.array([[st.binom.sf(l - 1, l + g, .5) if l + g else 1. for g in range(101)] for l in range(101)])
def gates(old, new, kold, knew, w=None):
    w = np.ones(100, int) if w is None else w
    l, g = int(((old > new) * w).sum()), int(((new > old) * w).sum())
    return [l > g, binp[min(l, 100), min(g, 100)] <= .05, bool((((knew == 1) & (kold == 0)) * w).sum())]
GN = ["any_drop", "paired_test", "new_critical"]
rr = np.array([gates(base[i], base[j], kb[i], kb[j]) for i in range(6) for j in range(6) if i != j])
hh = np.array([[gates(base[i], ed[e, r], kb[i], ke[e, r]) for i in range(6) for r in range(2)] for e in range(12)])
o["gates_A"] = {g: {"reruns": [int(rr[:, k].sum()), 30, float(rr[:, k].mean())], "edits": [int(hh[:, :, k].sum()), 144, float(hh[:, :, k].mean())], "difference": float(hh[:, :, k].mean() - rr[:, k].mean())} for k, g in enumerate(GN)}
def gateboot(seed, N, runs):
    rng = np.random.default_rng(seed); D = np.empty((N, 3)); a = np.r_[base, ed.reshape(24, 100)]; kk = np.r_[kb, ke.reshape(24, 100)]
    pb = [(i, j) for i in range(6) for j in range(6) if i != j]; I = np.array(pb)
    # per conversation arrays for every ordered base pair and base-edit pair
    L = lambda i, j: (a[i] > a[j]).astype(int)
    H = np.array([(i, 6 + 2 * e + r) for e in range(12) for i in range(6) for r in range(2)])
    f = lambda Q: (np.array([L(i, j) for i, j in Q]) @ G, np.array([L(j, i) for i, j in Q]) @ G, np.array([((kk[j] == 1) & (kk[i] == 0)).astype(int) for i, j in Q]) @ G)
    fr, fh = f(I), f(H)
    ev = lambda F, w: np.stack([(F[0] @ w) > (F[1] @ w), binp[(F[0] @ w).astype(int), (F[1] @ w).astype(int)] <= .05, (F[2] @ w) > 0], 1).astype(float)
    for n in range(N):
        w = np.bincount(rng.integers(0, 50, 50), minlength=50); we = np.bincount(rng.integers(0, 12, 12), minlength=12)
        wr = np.bincount(rng.integers(0, 6, 6), minlength=6) if runs else np.ones(6)
        r, h = ev(fr, w), ev(fh, w)
        q = wr[I[:, 0]] * wr[I[:, 1]]; q2 = np.repeat(we, 12) * wr[H[:, 0]]
        D[n] = (q2 @ h) / q2.sum() - ((q @ r) / q.sum() if q.sum() else np.nan)
    return {g: [float(v) for v in np.nanpercentile(D[:, k], [2.5, 97.5])] for k, g in enumerate(GN)}
c1, c2 = gateboot(5, 4000, False), gateboot(6, 4000, True)
for g in GN: o["gates_A"][g]["diff_ci_draw_edits_scenarios"] = c1[g]; o["gates_A"][g]["diff_ci_draw_edits_scenarios_base_runs"] = c2[g]
# score spread and margin
rs = ed.sum(2) / 100; bs = base.sum(1) / 100
ssw = ((bs - bs.mean()) ** 2).sum() + ((rs - rs.mean(1, keepdims=True)) ** 2).sum(); s2 = ssw / (5 + 12)
em = rs.mean(1); tau2 = em.var(ddof=1) - s2 / 2; tau2_shift = ((em - bs.mean()) ** 2).mean() - s2 * (1 / 2 + 1 / 6)
o["score_split"] = {"base_runs": bs.tolist(), "base_mean": bs.mean(), "edit_mean": em.mean(), "run_sd": s2 ** .5, "run_sd_base_only": bs.std(ddof=1), "edit_var_around_edit_mean": tau2, "edit_var_around_base": tau2_shift}
o["margin"] = {R: {"one_sided_edit_var_around_edit_mean": 1.645 * math.sqrt(2 * s2 / R + max(0, tau2)), "one_sided_edit_var_around_base": 1.645 * math.sqrt(2 * s2 / R + max(0, tau2_shift)), "rerun_part_only": 1.645 * math.sqrt(2 * s2 / R)} for R in (1, 2, 3, 5, 10, 20, 50, 100)}
# regressions at 0.7
rng = np.random.default_rng(7); W = np.array([np.bincount(rng.integers(0, 50, 50), minlength=50) for _ in range(10000)])
o["regressions_A"] = {}
for b in BAD:
    d = (pa[b, 1] - base.mean(0)) @ G; o["regressions_A"][b] = {"score": int(pa[b, 1].sum()), "change_points": float(d.sum()), "ci": [float(v) for v in np.percentile(W @ d, [2.5, 97.5])], "critical_convs": int(ka[b, 1].sum())}
# temperature 0
def wil(k, n, z=1.959963984540054):
    p = k / n; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return [k, n, max(0, c - h), min(1, c + h)]
raw = lambda x: [c["content"] for c in x["calls"]]
def zero(BL, vs):
    b0 = BL["base", 1]; p0, k0 = P(b0), K(b0); t = {}
    for v in vs:
        r = BL[v, 1]; p, k = P(r), K(r); l, g = (p0 > p), (p > p0); gg = gates(p0, p, k0, k)
        t[v] = {"score": int(p.sum()), "lost": int(l.sum()), "gained": int(g.sum()), "net_loss": int(l.sum() - g.sum()), "critical_convs": int(k.sum()), "new_critical_convs": int(((k == 1) & (k0 == 0)).sum()), **dict(zip(GN, map(bool, gg))),
                "text_changed": sum(raw(x) != raw(y) for x, y in zip(b0, r)), "first_reply_changed": sum(raw(x)[:1] != raw(y)[:1] for x, y in zip(b0, r)), "result_changed": int((p != p0).sum()),
                "lost_ids": [IDS[i] for i in np.flatnonzero(l)], "gained_ids": [IDS[i] for i in np.flatnonzero(g)], "critical_ids": [IDS[i] for i in np.flatnonzero(k)]}
    rep = BL["base", 2]; ref = {x["conv"]: x for x in b0}
    out = {"base": {"score": int(p0.sum()), "critical_convs": int(k0.sum()), "failed_ids": [IDS[i] for i in np.flatnonzero(1 - p0)]}, "versions": t,
      "blocks_harmless": {g: wil(sum(t[e][g] for e in EDITS), 12) for g in GN},
      "repeat_check": {"convs": len(rep), "same_result": sum(x["result"]["pass"] == ref[x["conv"]]["result"]["pass"] for x in rep), "same_all_text": sum(raw(x) == raw(ref[x["conv"]]) for x in rep), "texts": sum(len(x["calls"]) for x in rep), "texts_same": sum(p == q for x in rep for p, q in zip(raw(x), raw(ref[x["conv"]])))},
      "result_changed_total": sum(t[e]["result_changed"] for e in EDITS), "text_changed_total": sum(t[e]["text_changed"] for e in EDITS), "lost_total": sum(t[e]["lost"] for e in EDITS), "gained_total": sum(t[e]["gained"] for e in EDITS)}
    return out
o["B"], o["C"] = zero(B, EDITS + BAD), zero(C, EDITS)
for b in BAD:
    x = o["B"]["versions"][b]; ge = [e for e in EDITS if o["B"]["versions"][e]["net_loss"] >= x["net_loss"]]; x["harmless_with_net_loss_at_least"] = len(ge); x["which"] = ge; x["stands_out"] = not ge
o["note_gate_p_equal_05"] = "paired test blocks when p <= 0.05"
save("numbers.json", json.loads(json.dumps(o, default=float)))
print(json.dumps(o, default=float, indent=1))
