"""How the frozen rule behaves on made-up accuracies. Run before any real run; the
numbers are quoted in PROTOCOL.md.   python tests/sim_interval.py > raw/sim_interval.txt

World: right or wrong is drawn from a logit = level + arm effect + item + run noise,
plus, in the one-frame arm, an effect of the source frame (one per operator and
frame, the same in seeds s and s+4). In each world the arm effect is shifted so
that the true difference, averaged over the four source frames, is exactly the number shown."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy import stats as st
from scipy.optimize import brentq
from stats import decide, interval, signflip

rng = np.random.default_rng(1)
F = np.repeat(np.arange(9), 30)          # test frame of each item
OP = F // 3                              # operator of each item
sg = lambda x: 1 / (1 + np.exp(-x))
X, W = np.polynomial.hermite_e.hermegauss(40)
W = W / W.sum()
SD_ITEM, SD_EFF = 1.5, 0.8


def g(x, var):
    """Mean of sigmoid(x + noise with this variance)."""
    return (sg(np.asarray(x)[..., None] + np.sqrt(var) * X) * W).sum(-1)


def world(mu, target, sd_run, sd_src):
    """mu: level of the one-frame arm per operator; target: true difference per operator."""
    src = rng.normal(0, sd_src, (3, 4))
    vr = 1.25 * sd_run ** 2
    level = np.array([g(mu[o] + src[o], SD_ITEM ** 2 + vr).mean() for o in range(3)])
    shift = [brentq(lambda s: g(np.array(s), SD_ITEM ** 2 + SD_EFF ** 2 + vr) - min(level[o] + target[o], 0.9995), -30, 30) for o in range(3)]
    it, ie = rng.normal(0, SD_ITEM, 270), rng.normal(0, SD_EFF, 270)
    run = lambda: rng.normal(0, sd_run / 2, (8, 1)) + rng.normal(0, sd_run, (8, 9))[:, F]
    s = np.arange(8)[:, None]
    one = rng.random((8, 270)) < sg(np.array(mu)[OP] + src[OP, (s + OP) % 4] + it + run())
    spread = rng.random((8, 270)) < sg(np.array(shift)[OP] + it + ie + run())
    truth = np.mean([min(level[o] + target[o], 0.9995) - level[o] for o in range(3)])
    return spread.astype(float), one.astype(float), truth


def old_rule(d):
    """First plan: seed noise from all 8 seeds, 7 df, and a sign-flip test."""
    ns, ni = d.shape
    seed, item = d.mean(1), d.mean(0)
    res = d - seed[:, None] - item[None, :] + d.mean()
    vs, v = seed.var(ddof=1) / ns, 0.0
    for f in range(9):
        k = F == f
        w = (k.sum() / ni) ** 2
        v += w * (item[k].var(ddof=1) / k.sum() - res[:, k].var(ddof=0) * ns / (ns - 1) / (ns * k.sum()))
    h = st.t.ppf(.975, ns - 1) * np.sqrt(max(vs + v, vs))
    return d.mean() - h, d.mean() + h


def row(mu, target, sd_run, sd_src, n):
    R, V = [], {}
    for _ in range(n):
        a, b, T = world(mu, target, sd_run, sd_src)
        d = a - b
        lo0, hi0 = old_rule(d)
        m, lo, hi, se, p = interval(d, F)
        ops = {}
        for o in range(3):
            k = OP == o
            _, l, h, _, _ = interval(d[:, k], F[k])
            ops[o] = (a[:, k].mean(), b[:, k].mean(), l, h)
        v = decide((a.mean(), b.mean(), lo, hi), ops)
        V[v] = V.get(v, 0) + 1
        R.append((signflip(d) <= .05 and (lo0 > 0 or hi0 < 0), lo0 <= T <= hi0, lo > 0 or hi < 0, lo <= T <= hi, (hi - lo) / 2,
                  np.mean([(o[3] - o[2]) / 2 for o in ops.values()])))
    return np.mean(np.array(R, float), 0), V


SHORT = {"spread_better": "spread", "one_frame_better": "one", "no_difference_of_10_points": "no diff", "inconclusive": "open",
         "pooled_small_but_operators_differ_or_not_settled": "small, ops open", "floor_or_ceiling": "floor/ceil"}
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    print(f"{n} made-up experiments per row. 'found' = share where the rule names a better arm (false alarms when the true difference is 0).")
    print("true diff | source-frame sd | run sd | old rule: found cover | frozen rule: found cover | half width: pool, one operator | verdicts of the frozen rule, %")
    for t in (0.0, 0.10, 0.15):
        for sr in (0.5, 1.0):
            for sf in (0.0, 0.75, 1.5):
                r, V = row([0, 0, 0], [t] * 3, sr, sf, n)
                print(f"{t:5.2f} {sf:5.2f} {sr:4.1f} | {r[0]:.3f} {r[1]:.3f} | {r[2]:.3f} {r[3]:.3f} | {r[4]:.3f} {r[5]:.3f} | " +
                      ", ".join(f"{SHORT[k]} {100*v/n:.0f}" for k, v in sorted(V.items(), key=lambda x: -x[1])), flush=True)
    print("\nTwo operators near ceiling (true level about 98%), only 'or' can move:")
    for t in (0.0, 0.14, 0.25):
        for sf in (0.0, 1.0):
            r, V = row([-0.5, 6.0, 6.0], [t, 0, 0], 0.5, sf, n)
            print(f"'or' true diff {t:.2f}, source-frame sd {sf:.1f}: " + ", ".join(f"{SHORT[k]} {100*v/n:.1f}" for k, v in sorted(V.items(), key=lambda x: -x[1])), flush=True)
