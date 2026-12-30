"""The statistics for the primary comparison. d is a seeds x items matrix of
paired differences (spread correct minus one-frame correct: -1, 0 or 1).

In the one-frame arm the source frames rotate with the seed, with period 4.
So there are 4 frame combinations and seeds s and s+4 are repeats of the same one.
The conclusion is about the average over these four fixed combinations. The
noise between runs is therefore taken from the 4 pairs of repeats only, not from
all 8 seeds: a real difference between frames is not noise."""
import itertools
import numpy as np
from scipy import stats as st

PAIRS = [(0, 4), (1, 5), (2, 6), (3, 7)]
SESOI = 0.10     # smallest difference called useful, fixed before any run


def interval(d, strata, level=0.95):
    """Mean difference, interval, standard error and two-sided p.
    Variance = run part (4 pairs of repeats, 4 df) + item part (within test frame) - part counted twice."""
    ns, ni = d.shape
    assert ns == 8, "rows must be seeds 0 to 7"
    m = float(d.mean())
    half = np.array([(d[a] - d[b]) / np.sqrt(2) for a, b in PAIRS])     # each has the variance of one run's row
    v_run = (half.mean(1) ** 2).mean() / ns
    item = d.mean(0)
    v_item = v_both = 0.0
    for f in np.unique(strata):
        k = strata == f
        w = (k.sum() / ni) ** 2
        v_item += w * item[k].var(ddof=1) / k.sum()
        v_both += w * half[:, k].var(axis=1, ddof=1).mean() / (ns * k.sum())
    se = float(np.sqrt(max(v_run + v_item - v_both, v_run, 1e-12)))
    h = float(st.t.ppf(0.5 + level / 2, len(PAIRS))) * se
    p = float(2 * st.t.sf(abs(m) / se, len(PAIRS)))
    return m, max(m - h, -1.0), min(m + h, 1.0), se, p


def stuck(a, b):
    """'ceiling' if both arms are above 95%, 'floor' if both are below 5%, else None. Used for the pool and for each operator."""
    return "ceiling" if min(a, b) > 0.95 else "floor" if max(a, b) < 0.05 else None


def decide(pool, ops):
    """The frozen rule. pool = (spread, one-frame, low, high); ops = {operator: the same four numbers}."""
    a, b, lo, hi = pool
    free = {o: v for o, v in ops.items() if not stuck(v[0], v[1])}
    if stuck(a, b) or not free:
        return "floor_or_ceiling"
    if lo > 0:
        return "spread_better"
    if hi < 0:
        return "one_frame_better"
    inside = lambda l, h: l > -SESOI and h < SESOI
    if inside(lo, hi):
        return "no_difference_of_10_points" if all(inside(v[2], v[3]) for v in free.values()) else "pooled_small_but_operators_differ_or_not_settled"
    return "inconclusive"


def signflip(d):
    """Exact two-sided sign-flip test on the 8 seed means. Shown beside the result, not used by the rule:
    it counts differences between source frames as noise."""
    s = d.mean(1)
    obs = abs(s.sum())
    signs = np.array(list(itertools.product([1, -1], repeat=len(s))))
    return float((np.abs(signs @ s) >= obs - 1e-12).mean())
