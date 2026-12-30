"""Design work done before any patch existed: which 95% interval for the mean of per-bug shares keeps its promise?
Made-up data only. Bugs differ a lot (many near 0 or 1); accepted patches per bug vary from 1 to 20."""
import json
from pathlib import Path
import numpy as np
from scipy import stats

rng = np.random.default_rng(7)
B, R = 2000, 1500


def draw(mean, conc, n):
    p = rng.beta(mean * conc, (1 - mean) * conc, n)
    m = rng.integers(1, 21, n)
    return rng.binomial(m, p) / m


rows = []
for n in (18, 25):
    for mean in (0.10, 0.20, 0.35, 0.50):
        for conc in (0.5, 2.0):
            hit = {"percentile": 0, "t": 0}
            above = {"percentile": 0, "t": 0}
            for _ in range(R):
                x = draw(mean, conc, n)
                bs = x[rng.integers(0, n, (B, n))].mean(1)
                ci = {"percentile": np.quantile(bs, [0.025, 0.975])}
                h = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / n ** 0.5
                ci["t"] = (x.mean() - h, x.mean() + h)
                for k, (lo, hi) in ci.items():
                    hit[k] += lo <= mean <= hi
                    above[k] += lo > mean
            rows.append(dict(bugs=n, true_mean=mean, spread=conc,
                             **{f"cover_{k}": round(v / R, 3) for k, v in hit.items()},
                             **{f"lower_limit_above_truth_{k}": round(v / R, 3) for k, v in above.items()}))
            print(rows[-1], flush=True)
Path(__file__).with_suffix(".json").write_text(json.dumps(rows, indent=1))
