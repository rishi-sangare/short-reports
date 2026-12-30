"""Statistics used by analyze.py. No file access. Every function is tested on made-up data in tests/test_all.py.
Outcomes are 0/1 arrays: base is (runs, conversations); edits is (edits, runs, conversations)."""
import numpy as np
from scipy.stats import binom, norm


def within(x):
    """Per conversation: share of run pairs (same version) that disagree. x: (..., runs, conv)."""
    n = x.shape[-2]; p = x.mean(-2)
    return 2 * n / (n - 1) * p * (1 - p)


def cross(b, e):
    """Per conversation: share of (base run, edited run) pairs that disagree."""
    p, q = b.mean(-2), e.mean(-2)
    return p + q - 2 * p * q


def excess(base, edits):
    """D[edit, conv]: cross disagreement minus the mean of the two same-version disagreements.
    Its expected value is (p_base - p_edit)^2, so it is 0 when the edit changes nothing."""
    return cross(base[None], edits) - (within(base)[None] + within(edits)) / 2


def permutation_p(base, edits, n=20000, seed=1):
    """Null: every run, base or edited, has the same pass chances. Whole runs swap labels. One-sided, because (p-q)^2 cannot be negative."""
    rng = np.random.default_rng(seed)
    nb, (E, r, C) = len(base), edits.shape
    pool = np.concatenate([base, edits.reshape(E * r, C)]).astype(float)
    obs = excess(base, edits).mean(); hits = 0
    for _ in range(n):
        q = pool[rng.permutation(len(pool))]
        hits += excess(q[:nb], q[nb:].reshape(E, r, C)).mean() >= obs - 1e-12
    return (1 + hits) / (1 + n)


def _weights(E, groups, n, seed):
    """Bootstrap weights: edits drawn again, and whole scenarios (all their conversations together) drawn again."""
    rng = np.random.default_rng(seed); _, g = np.unique(np.asarray(groups), return_inverse=True); G = g.max() + 1
    we = rng.multinomial(E, np.ones(E) / E, n) / E; wc = rng.multinomial(G, np.ones(G) / G, n)[:, g].astype(float)
    return we, wc / wc.sum(1, keepdims=True)


def two_way_interval(D, n=10000, seed=2, level=0.95, groups=None):
    """Percentile interval for the mean of D, drawing edits and scenarios again together. No groups: single conversations are drawn."""
    we, wc = _weights(len(D), np.arange(D.shape[1]) if groups is None else groups, n, seed)
    m = np.einsum("be,ec,bc->b", we, D, wc, optimize=True)
    return [float(v) for v in np.quantile(m, [(1 - level) / 2, (1 + level) / 2])]


def added_against_rerun(base, edits, groups, n=10000, seed=2):
    """X = disagreement that edits add, Y = disagreement between reruns. A base run and an edited run disagree X + Y of the time.
    Intervals for X, Y, X - Y and X / Y come from the same draws of edits and scenarios."""
    D = excess(base, edits); W = (within(base)[None] + within(edits)) / 2; we, wc = _weights(len(D), groups, n, seed)
    x, y = (np.einsum("be,ec,bc->b", we, M, wc, optimize=True) for M in (D, W)); X, Y = float(D.mean()), float(W.mean())
    q = lambda v: [float(t) for t in np.quantile(v, [0.025, 0.975])]
    out = {"added_by_edits": X, "added_interval95": q(x), "rerun": Y, "rerun_interval95": q(y), "added_minus_rerun": X - Y, "added_minus_rerun_interval95": q(x - y), "ratio": None, "ratio_interval95": None}
    if Y > 0 and (y > 0).mean() > 0.975:  # with fewer draws above 0 the ratio has no usable upper end
        r = np.where(y > 0, x / np.where(y > 0, y, 1), np.inf)
        out["ratio"] = X / Y; out["ratio_interval95"] = [float(v) if np.isfinite(v) else None for v in (np.quantile(r, 0.025, method="lower"), np.quantile(r, 0.975, method="higher"))]
    return out


def gate_difference(rr, eb, n=10000, seed=4):
    """Block rate of harmless edits minus block rate of reruns, on this suite.
    rr[c, b]: does the gate block base run c against base run b. eb[e, r, b]: the same for run r of edit e.
    Interval: edits and base runs are drawn again; a run is never compared with itself."""
    rng = np.random.default_rng(seed); nb, E = len(rr), len(eb); off = 1 - np.eye(nb); K = eb.mean(1)
    a, b = K.mean(), (rr * off).sum() / off.sum()
    we = rng.multinomial(E, np.ones(E) / E, n) / E; wb = rng.multinomial(nb, np.ones(nb) / nb, n) / nb
    pairs = np.einsum("bi,ij,bj->b", wb, off, wb, optimize=True); ok = pairs > 0
    d = np.einsum("be,ej,bj->b", we, K, wb, optimize=True)[ok] - np.einsum("bi,ij,bj->b", wb, rr * off, wb, optimize=True)[ok] / pairs[ok]
    return {"harmless_rate": float(a), "rerun_rate": float(b), "difference": float(a - b), "interval95": [float(v) for v in np.quantile(d, [0.025, 0.975])]}


def wilson(k, n, z=norm.ppf(0.975)):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; m = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(max(0, m - h)), float(min(1, m + h))]


def paired_exact_p(base_run, cand_run):
    """One-sided exact test on flipped conversations: are there more losses than gains than a fair coin would give?"""
    loss = int(((base_run == 1) & (cand_run == 0)).sum()); gain = int(((base_run == 0) & (cand_run == 1)).sum())
    return float(binom.sf(loss - 1, loss + gain, 0.5)) if loss + gain else 1.0


def gates(base_run, cand_run, base_crit, cand_crit):
    """True means the gate blocks the candidate."""
    return {"any_drop": bool(cand_run.sum() < base_run.sum()), "paired_test": paired_exact_p(base_run, cand_run) < 0.05, "new_critical": bool(((cand_crit == 1) & (base_crit == 0)).any())}


def variance_split(base, edits):
    """Suite score (share passed) of one run = version mean + rerun noise. Returns the pieces, in score units.
    Conversations are run apart with their own seeds, so rerun variance of the score is sum p(1-p) / C^2 = mean(within) / 2 / C."""
    E, r, C = edits.shape; nb = len(base)
    ws, wt = [], []
    if nb > 1: ws.append(within(base).mean()); wt.append(nb - 1)
    if r > 1: ws.append(within(edits).mean()); wt.append(E * (r - 1))
    rerun = float(np.average(ws, weights=wt)) / 2 / C if ws else 0.0
    m = edits.mean((1, 2))
    edit = float(m.var(ddof=1)) - rerun / r
    return {"rerun_var": rerun, "edit_var_raw": edit, "edit_var": max(0.0, edit), "mean_shift": float(m.mean() - base.mean())}


def margin(v, k, z=norm.ppf(0.95)):
    """Drop in score that a harmless edit exceeds 5% of the time with k runs per side (normal model). Returns (reruns only, with edits)."""
    a = z * np.sqrt(2 * v["rerun_var"] / k)
    return float(a), float(z * np.sqrt(2 * v["rerun_var"] / k + v["edit_var"]) - v["mean_shift"])


# --- made-up data ---
def fake_profile(rng, C=100, between=0.22):
    """Pass chances: most conversations always pass, 8% always fail, a share `between` sits in between.
    0.22 gives about 7% rerun disagreement, 0.094 about 3%, 0.031 about 1%."""
    kind = rng.random(C)
    return np.where(kind < 0.92 - between, 1.0, np.where(kind < 1 - between, 0.0, rng.beta(1.2, 0.8, C)))


def fake(rng, nb=6, E=12, r=2, C=100, hit=0.0, p=None, down=0.5, between=0.22, twins=False, lost=0):
    """twins: conversations i and i + C/2 share all pass chances, as near copies of one scenario would.
    lost: this many always-pass conversations are always failed by half of the edits.
    hit = chance that an edit moves a conversation. A moved conversation gets a new pass chance: 0 with chance `down`, else 1 (or the reverse of a fixed one)."""
    p = fake_profile(rng, C, between) if p is None else p
    if twins: p = np.tile(p[:C // 2], 2)
    q = np.tile(p, (E, 1)); moved = rng.random((E, C)) < hit; new = (rng.random((E, C)) > down).astype(float)
    if twins: moved, new = (np.tile(x[:, :C // 2], 2) for x in (moved, new))
    q = np.where(moved, np.where((p == 1) | (p == 0), 0.5, new), q)
    if lost: q[:E // 2, np.flatnonzero(p == 1)[:lost]] = 0
    base = (rng.random((nb, C)) < p).astype(int); edits = (rng.random((E, r, C)) < q[:, None]).astype(int)
    return base, edits, ((q - p) ** 2)
