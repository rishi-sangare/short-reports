"""CR2 (Bell & McCaffrey 2002; Pustejovsky & Tipton 2018) with Satterthwaite df, working covariance = identity."""
import math, numpy as np
def betacf(a, b, x):
    tiny = 1e-300; qab = a+b; qap = a+1; qam = a-1; c = 1.; d = 1-qab*x/qap; d = tiny if abs(d) < tiny else d; d = 1/d; h = d
    for m in range(1, 1000):
        m2 = 2*m; aa = m*(b-m)*x/((qam+m2)*(a+m2))
        d = 1+aa*d; d = d if abs(d) > tiny else tiny; c = 1+aa/c; c = c if abs(c) > tiny else tiny; d = 1/d; h *= d*c
        aa = -(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d = 1+aa*d; d = d if abs(d) > tiny else tiny; c = 1+aa/c; c = c if abs(c) > tiny else tiny; d = 1/d; de = d*c; h *= de
        if abs(de-1) < 1e-15: break
    return h
def betai(a, b, x):
    if x <= 0: return 0.
    if x >= 1: return 1.
    bt = math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))
    return bt*betacf(a, b, x)/a if x < (a+1)/(a+b+2) else 1-bt*betacf(b, a, 1-x)/b
def t_p2(t, df): return betai(df/2, .5, df/(df+t*t))
def t_q(df, p2=.05):
    lo, hi = 0., 1e4
    for _ in range(200):
        mid = (lo+hi)/2
        if t_p2(mid, df) > p2: lo = mid
        else: hi = mid
    return (lo+hi)/2
def inv_sqrt(S):
    w, U = np.linalg.eigh((S+S.T)/2)
    k = w > 1e-9
    return (U[:, k]/np.sqrt(w[k])) @ U[:, k].T
def cr2(y, X, cl, c):
    """general, literal version. c = contrast"""
    y = np.asarray(y, float); X = np.asarray(X, float); cl = np.asarray(cl)
    M = np.linalg.pinv(X.T @ X); b = M @ X.T @ y; e = y - X @ b
    H = X @ M @ X.T; IH = np.eye(len(y)) - H
    v = 0.; P = []
    for g in sorted(set(cl.tolist())):
        i = np.flatnonzero(cl == g)
        a = inv_sqrt(IH[np.ix_(i, i)]) @ X[i] @ M @ c      # weights on residuals of cluster g
        v += float(a @ e[i])**2
        P.append(IH[i].T @ a)
    P = np.array(P); G = P @ P.T
    df = np.trace(G)**2/np.sum(G*G)
    est = float(c @ b); se = math.sqrt(v); q = t_q(df)
    return dict(est=est, se=se, df=float(df), lo=est-q*se, hi=est+q*se, p=t_p2(est/se, df) if se > 0 else None)
def two_group(y1, c1, y0, c0):
    y = np.r_[y1, y0]; d = np.r_[np.ones(len(y1)), np.zeros(len(y0))]
    return cr2(y, np.c_[np.ones(len(y)), d], np.r_[c1, c0], np.array([0., 1.]))
def mean_cr2(y, cl): return cr2(y, np.ones((len(y), 1)), cl, np.array([1.]))
def within(y1, c1, y0, c0):
    y = np.r_[y1, y0]; cl = np.r_[c1, c0]; d = np.r_[np.ones(len(y1)), np.zeros(len(y0))]
    u = sorted(set(cl.tolist())); D = np.array([[1.*(x == r) for r in u] for x in cl])
    X = np.c_[d, D]; c = np.zeros(X.shape[1]); c[0] = 1
    return cr2(y, X, cl, c)
def equal_weight(y1, c1, y0, c0, k=3):
    y1, c1, y0, c0 = map(np.asarray, (y1, c1, y0, c0)); ds = []
    for r in sorted(set(c1.tolist()) & set(c0.tolist())):
        a, b = y1[c1 == r], y0[c0 == r]
        if len(a) >= k and len(b) >= k: ds.append(a.mean()-b.mean())
    ds = np.array(ds); se = ds.std(ddof=1)/math.sqrt(len(ds)); q = t_q(len(ds)-1)
    return dict(est=float(ds.mean()), lo=float(ds.mean()-q*se), hi=float(ds.mean()+q*se), n=len(ds))
def boot_issue(y1, y0, B=20000, seed=77):
    r = np.random.default_rng(seed); y1 = np.asarray(y1, float); y0 = np.asarray(y0, float)
    d = np.array([y1[r.integers(0, len(y1), len(y1))].mean()-y0[r.integers(0, len(y0), len(y0))].mean() for _ in range(B)])
    return [float(q) for q in np.percentile(d, [2.5, 97.5])]
def boot_repo(y1, c1, y0, c0, B=20000, seed=78):
    r = np.random.default_rng(seed); u = sorted(set(c1) | set(c0)); ix = {k: i for i, k in enumerate(u)}
    T = np.zeros((len(u), 4))
    for y, c in zip(y1, c1): T[ix[c], 0] += y; T[ix[c], 1] += 1
    for y, c in zip(y0, c0): T[ix[c], 2] += y; T[ix[c], 3] += 1
    S = T[r.integers(0, len(u), (B, len(u)))].sum(1)
    S = S[(S[:, 1] > 0) & (S[:, 3] > 0)]
    d = S[:, 0]/S[:, 1]-S[:, 2]/S[:, 3]
    return [float(q) for q in np.percentile(d, [2.5, 97.5])]
def boot_repo_mean(y, c, B=20000, seed=79):
    r = np.random.default_rng(seed); u = sorted(set(c)); ix = {k: i for i, k in enumerate(u)}; T = np.zeros((len(u), 2))
    for a, k in zip(y, c): T[ix[k], 0] += a; T[ix[k], 1] += 1
    S = T[r.integers(0, len(u), (B, len(u)))].sum(1); d = S[:, 0]/S[:, 1]
    return [float(q) for q in np.percentile(d, [2.5, 97.5])]
