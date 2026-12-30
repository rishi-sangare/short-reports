"""Design work done before any main-run patch existed: does the interval for the fixed 27 flaws and 4 models hold the truth?
Made-up data only. Each flaw and model has its own chance of being accepted and of being bad. The truth is the mean over
flaws of (expected bad and accepted) / (expected accepted). 5 samples per flaw and model, as in the study."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness"))
from analyze import interval_fixed

g, R, out = np.random.default_rng(11), 600, []
for mean in (0.05, 0.20, 0.40):
    for spread in (0.5, 2.0):  # small: most flaws near 0% or 100%
        hit = low = high = 0
        for i in range(R):
            q = np.clip(g.beta(mean * spread, (1 - mean) * spread, (27, 1)) + g.normal(0, 0.1, (27, 4)), 0, 1)
            a = g.beta(1.5, 1.0, (27, 4))
            truth = ((a * q).sum(1) / a.sum(1)).mean()
            acc = g.random((27, 4, 5)) < a[..., None]
            lo, hi = interval_fixed(acc, g.random((27, 4, 5)) < q[..., None], seed=i, boot=1000)
            hit += lo <= truth <= hi
            low += hi < truth
            high += lo > truth
        out.append(dict(true_mean_about=mean, spread=spread, holds_truth=round(hit / R, 3), too_low=round(low / R, 3), too_high=round(high / R, 3)))
        print(out[-1], flush=True)
Path(__file__).with_suffix(".json").write_text(json.dumps(out, indent=1))
