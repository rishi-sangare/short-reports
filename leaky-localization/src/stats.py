"""The estimates and intervals. Pure functions on arrays, so they can be tested on made-up data."""
import numpy as np
from scipy import stats as st

def parts(y0, y1, named):
    """y0 = hit on the original text, y1 = hit after deletion (equal to y0 for issues without the name).
    gap = named minus other, original text. effect = drop on named issues when the name is deleted. rest = gap - effect."""
    a, m, o = y0[named].mean(), y1[named].mean(), y0[~named].mean()
    return np.array([a - o, a - m, m - o])

def repo_bootstrap(y0, y1, named, repo, n=10000, seed=20261230):
    """Resample whole repositories; recompute gap, effect and rest together. Draws with an empty group are redrawn and counted."""
    rng = np.random.default_rng(seed); R = np.unique(repo); G = len(R)
    s = np.array([[(named & (repo == r)).sum(), y0[named & (repo == r)].sum(), y1[named & (repo == r)].sum(), (~named & (repo == r)).sum(), y0[~named & (repo == r)].sum()] for r in R], float)
    out, redrawn = [], 0
    while len(out) < n:
        w = np.bincount(rng.integers(0, G, G), minlength=G) @ s
        if w[0] == 0 or w[3] == 0: redrawn += 1; continue
        out.append([w[1] / w[0] - w[4] / w[3], (w[1] - w[2]) / w[0], w[2] / w[0] - w[4] / w[3]])
    return np.array(out), redrawn

def issue_bootstrap(y0, y1, named, n=10000, seed=20261230):
    """Resample issues inside each group."""
    rng = np.random.default_rng(seed); a, m, o = y0[named], y1[named], y0[~named]
    i = rng.integers(0, len(a), (n, len(a))); j = rng.integers(0, len(o), (n, len(o)))
    A, M, O = a[i].mean(1), m[i].mean(1), o[j].mean(1); return np.stack([A - O, A - M, M - O], 1)

def cr2(y, X, repo, c):
    """Least squares with the CR2 cluster-robust variance and Satterthwaite degrees of freedom (Bell and McCaffrey; Pustejovsky and Tipton)
    for the contrast c'b. Working model: independent errors of equal variance. Returns estimate, se, df, p, 95% interval."""
    X = np.asarray(X, float); B = np.linalg.pinv(X.T @ X); b = B @ X.T @ y; e = y - X @ b; H = X @ B @ X.T; N = len(y); g_ = []
    for r in np.unique(repo):
        i = np.where(repo == r)[0]; A = np.eye(len(i)) - H[np.ix_(i, i)]; w, U = np.linalg.eigh(A); q = np.where(w > 1e-9, 1 / np.sqrt(np.clip(w, 1e-9, None)), 0)
        g = np.zeros(N); g[i] = (U * q) @ U.T @ X[i] @ B @ c; g_.append(g)          # g_[r]'e is this cluster's part of c'b
    P = np.array(g_); v = float(((P @ e) ** 2).sum()); se = np.sqrt(v); K = P @ (np.eye(N) - H) @ P.T
    df = np.trace(K) ** 2 / (K ** 2).sum(); est = float(c @ b)
    if se == 0: return dict(est=est, se=0.0, df=float(df), p=None, lo=est, hi=est)
    tq = st.t.ppf(.975, df); return dict(est=est, se=float(se), df=float(df), p=float(2 * st.t.sf(abs(est / se), df)), lo=float(est - tq * se), hi=float(est + tq * se))

def cr2_rest(y0, y1, named, repo):
    y = np.where(named, y1, y0).astype(float); return cr2(y, np.c_[np.ones(len(y)), named], repo, np.array([0., 1.]))

def cr2_within(y0, y1, named, repo):
    """The rest from least squares with one level per repository, so only named and other issues of the same repository are compared. CR2 interval."""
    y = np.where(named, y1, y0).astype(float); R, ri = np.unique(repo, return_inverse=True)
    return cr2(y, np.c_[named.astype(float), np.eye(len(R))[ri]], repo, np.r_[1., np.zeros(len(R))])

def within_repo(y0, y1, named, repo, min_each=3):
    """Equal weight per repository: the rest inside each repository that has both groups, then an ordinary t interval over repositories."""
    rows = {}
    for r in np.unique(repo):
        k = repo == r
        if (k & named).sum() >= min_each and (k & ~named).sum() >= min_each: rows[str(r)] = parts(y0[k], y1[k], named[k])
    V = np.array(list(rows.values()))
    if len(V) < 2: return None
    m, s = V.mean(0), V.std(0, ddof=1) / np.sqrt(len(V)); q = st.t.ppf(.975, len(V) - 1)
    return dict(repos=len(V), est=m, lo=m - q * s, hi=m + q * s, per_repo=rows)

def pct(b): return np.percentile(b, 2.5, axis=0), np.percentile(b, 97.5, axis=0)
def boot_p(b): return min(1.0, 2 * min((1 + (b <= 0).sum()) / (1 + len(b)), (1 + (b >= 0).sum()) / (1 + len(b))))
