"""Which interval can be trusted with these uneven repositories, and how likely is a clear answer?
Made-up outcomes on the REAL numbers of named and other issues per repository. Uses counts only, never a ranking. Writes results/simulation.json.

  python src/simulate.py [--reps 2000]

Two targets. "new": the expected rest over repositories drawn at random, like these. "these": the rest with the rates of the drawn repositories held fixed.
"""
import argparse, json, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common import p, read_jsonl
from stats import *

CASES = [(d, sa, sd) for d in (0.0, 0.6) for sa, sd in ((0, 0), (0.5, 0), (0.5, 0.4), (0.9, 0.6))]
def f(x): return 1 / (1 + np.exp(-x))

def case(job):
    """d = logit shift of named issues with the name deleted, sa/sd = how much repositories differ in level and in shift. Other issues have a base rate of one half."""
    ds, n_case, d, sa, sd, reps = job; rng = np.random.default_rng([1, n_case])
    it = read_jsonl(p("data", ds, "items.jsonl")); named = np.array([i["named"] for i in it]); repo = np.array([i["repo"] for i in it]); R, ri = np.unique(repo, return_inverse=True)
    u = rng.normal(size=(400000, 2)); new = f(d + np.hypot(sa, sd) * u[:, 0]).mean() - f(sa * u[:, 1]).mean()
    M = ("cr2", "repo_bootstrap", "issue_bootstrap"); hit = {(k, t): [] for k in M for t in ("new", "these")}; wid = {k: [] for k in M}; rej = {k: [] for k in M}; dfs = []
    for _ in range(reps):
        A, D = rng.normal(0, sa, len(R)) if sa else np.zeros(len(R)), rng.normal(0, sd, len(R)) if sd else np.zeros(len(R)); pr = f(A[ri] + named * (d + D[ri]))
        these = pr[named].mean() - pr[~named].mean()
        y1 = (rng.random(len(it)) < pr).astype(float); y0 = np.where(named, np.maximum(y1, rng.random(len(it)) < .05), y1)
        lo, hi = pct(repo_bootstrap(y0, y1, named, repo, n=600, seed=int(rng.integers(1 << 31)))[0]); c = cr2_rest(y0, y1, named, repo); dfs.append(c["df"])
        li, hi_i = pct(issue_bootstrap(y0, y1, named, n=600, seed=int(rng.integers(1 << 31))))
        for k, l, h in (("repo_bootstrap", lo[2], hi[2]), ("cr2", c["lo"], c["hi"]), ("issue_bootstrap", li[2], hi_i[2])):
            hit[k, "new"].append(l <= new <= h); hit[k, "these"].append(l <= these <= h); wid[k].append(h - l); rej[k].append(l > 0 or h < 0)
    row = dict(set=ds, shift=d, sd_level=sa, sd_shift=sd, truth_new=round(float(new), 4), cr2_df=round(float(np.mean(dfs)), 1))
    for k in M: row |= {f"{k}_covers_new": round(float(np.mean(hit[k, "new"])), 3), f"{k}_covers_these": round(float(np.mean(hit[k, "these"])), 3), f"{k}_width": round(float(np.mean(wid[k])), 3), f"{k}_excludes0": round(float(np.mean(rej[k])), 3)}
    return row

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=2000); a = ap.parse_args(); out = []
    with ProcessPoolExecutor(6) as ex:
        for row in ex.map(case, [(ds, i, *c, a.reps) for ds in ("loc", "verified") for i, c in enumerate(CASES)]): out.append(row); print(row, flush=True)
    os.makedirs(p("results"), exist_ok=True); json.dump({"reps": a.reps, "rows": out}, open(p("results", "simulation.json"), "w"), indent=1)
