"""Planning check on made-up data only: false alarm rate, power, how often each conclusion comes out, and interval coverage.
python power.py  ->  data/power.json
noise: chance that two runs of the same version disagree on a conversation. Two worlds are tried at each noise level:
  hit : each edit moves each scenario with this chance (both copies of a scenario move together, the worst case for the interval)
  lost: this many conversations are always failed by half of the edits, and nothing else changes"""
import collections, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import stats as st
from analyze import conclude

NOISE = {0.07: 0.22, 0.03: 0.094, 0.01: 0.031}  # target rerun disagreement -> share of conversations with a chance in between
GROUPS = np.arange(100) % 50; N = 400


def one(args):
    nb, noise, hit, lost, s = args; rng = np.random.default_rng([nb, int(noise * 100), int(hit * 1000), lost, s])
    b, e, d = st.fake(rng, nb=nb, hit=hit, lost=lost, between=NOISE[noise], twins=not lost)
    x = st.added_against_rerun(b, e, GROUPS, 1000, s); p = st.permutation_p(b, e, 299, s); lo, hi = x["added_interval95"]
    return p < 0.05, d.mean(), x["added_by_edits"], x["rerun"], lo <= d.mean() <= hi, conclude(p, (lo, hi)), x["added_minus_rerun_interval95"][0] > 0


def gate_once(args):
    """Does the interval for the any-drop gate cover the true difference in block rates? The suite is fixed, runs and edits are drawn."""
    noise, hit, s = args; rng = np.random.default_rng([9, int(noise * 100), int(hit * 1000), s]); p = st.fake_profile(rng, 100, NOISE[noise])
    big_b, big_e, _ = st.fake(rng, nb=2000, E=2000, r=1, p=p, hit=hit); T, S = big_b.sum(1), big_e[:, 0].sum(1)
    true = np.mean(S[:, None] < T[None]) - np.mean(T[:, None] < T[None]) * 2000 / 1999
    b, e, _ = st.fake(rng, nb=6, p=p, hit=hit); t, u = b.sum(1), e.sum(2)
    lo, hi = st.gate_difference((t[:, None] < t[None]).astype(float), (u[:, :, None] < t[None, None]).astype(float), 1000, s)["interval95"]
    return true, lo <= true <= hi, hi - lo


if __name__ == "__main__":
    out = {"primary": [], "gate_difference": []}
    with ProcessPoolExecutor(6) as ex:
        for nb in (6, 8):
            for noise in NOISE:
                for hit, lost in ((0.0, 0), (0.02, 0), (0.04, 0), (0.08, 0), (0.0, 1), (0.0, 2)):
                    r = list(ex.map(one, [(nb, noise, hit, lost, s) for s in range(N)], chunksize=20)); c = collections.Counter(x[5] for x in r); m = lambda i: round(float(np.mean([x[i] for x in r])), 4)
                    out["primary"].append({"base_runs": nb, "hit": hit, "lost": lost, "rerun_disagreement": m(3), "true_added": m(1), "mean_estimate": m(2), "share_significant": m(0), "interval_covers_truth": m(4), "says_more_than_reruns": m(6), "conclusions": {k: v / N for k, v in sorted(c.items())}})
                    print(out["primary"][-1], flush=True)
        for noise in NOISE:
            for hit in (0.0, 0.04):
                r = list(ex.map(gate_once, [(noise, hit, s) for s in range(N)], chunksize=20)); m = lambda i: round(float(np.mean([x[i] for x in r])), 3)
                out["gate_difference"].append({"noise": noise, "hit": hit, "true_difference": m(0), "interval_covers_truth": m(1), "mean_width": m(2)}); print(out["gate_difference"][-1], flush=True)
    pathlib.Path(__file__).with_name("data").joinpath("power.json").write_text(json.dumps(out, indent=1) + "\n")
