"""Numbers that the paper needs and that no other file holds. CPU only, changes nothing outside this folder.
   ../../_env/.venv/bin/python -B derived.py          (from this folder) writes derived.json
1. 95% t intervals over the ten kinds for two post-run differences, from recheck/extra_numbers.json and results/results.json.
2. The spread between kinds in the made-up data behind the plan's power numbers: simulate() of tests/test_analyze.py, same
   seed and order as there. The test prints the mean width of the interval; the spread follows from it by arithmetic.
3. Added during the AI review of the text: means and counts under all three rules for "right", the answers on familiar kinds, and
   how many test requests the pilot's models had already answered. Answers are judged by the frozen code (analyze.load)."""
import json, os, pathlib, sys
import numpy as np
from scipy import stats
H = pathlib.Path(__file__).resolve().parent; P = H.parent
sys.path[:0] = [str(P / "tests"), str(P / "code")]
from test_analyze import simulate                                   # the frozen file, imported and not changed
Q = stats.t.ppf(.975, 9)
def tint(d):
    d = 100 * np.asarray(d); se = d.std(ddof=1) / np.sqrt(len(d)); q = stats.t.ppf(.975, len(d) - 1)
    return {"mean": round(d.mean(), 3), "lo": round(d.mean() - q * se, 3), "hi": round(d.mean() + q * se, 3), "n": len(d)}
X = json.load(open(P / "recheck/extra_numbers.json"))["per_kind"]; R = json.load(open(P / "results/results.json"))
hk = [r for r in R["exploratory"]["hidden_kind"] if r["right_means"] == "filters"]
out = {"note": "computed for the paper, after the run, not planned; points",
       "wrong_and_kept_hidden_minus_seen": tint([v["share_of_requests"] - v["same_measure_when_seen_nine"] for v in X.values()]),
       "accuracy_hidden_minus_seen_nine": tint([r["hidden_accuracy"] - r["seen_accuracy_nine_models"] for r in hk]),
       "mean_hidden_accuracy": round(100 * np.mean([r["hidden_accuracy"] for r in hk]), 3),
       "mean_seen_accuracy_nine": round(100 * np.mean([r["seen_accuracy_nine_models"] for r in hk]), 3),
       "mean_big_accuracy": round(100 * np.mean([r["big_accuracy"] for r in hk]), 3),
       "mean_rate_hidden": round(100 * np.mean([r["rate_hidden"] for r in R["primary"]["per_kind"].values()]), 3),
       "mean_rate_seen": round(100 * np.mean([r["rate_seen_nine_models"] for r in R["primary"]["per_kind"].values()]), 3), "made_up_data": {}}
rng = np.random.default_rng(4)
for name, a in (("no effect, identical models", (0.0, 0.0)), ("no effect, small model quirks", (0.0, 0.1)), ("no effect, larger model quirks", (0.0, 0.3)),
                ("small rise, kinds differ", (0.25, 0.1, 0.25)), ("medium rise, kinds differ", (0.40, 0.1, 0.4)),
                ("large rise, kinds differ", (0.75, 0.1, 0.75)), ("small rise, larger model quirks", (0.25, 0.3, 0.0))):
    s = simulate(1000, rng, *a); s["sd between kinds, points, from the mean width"] = round(100 * s["mean interval width"] / 2 / Q * np.sqrt(10), 1); out["made_up_data"][name] = s

# ---- 3. by rule, familiar kinds, and the pilot's saved answers
import analyze as A
from common import KINDS, read_jsonl
D = A.load(str(P / "raw")); T = D["test"]; _, TH, _ = A.rates(T, D["valid"]); RT = A.rates(T, D["valid"])[0]
mean = lambda x: round(100 * float(np.mean(x)), 3)
out["by_rule"], out["familiar"] = {}, {}
for lab in A.LABELS:
    r = [x for x in R["exploratory"]["hidden_kind"] if x["right_means"] == lab]; c = dict.fromkeys(("right", "wrong", "wrong_kept", "right_escalated", "wrong_escalated"), 0); share = []; b, s, e = [], [], []
    for k in range(10):
        m = T["kind"] == k; y = T[lab][k + 1][m]; esc = T["min"][k + 1][m] < TH[k + 1]; share.append((~y & ~esc).mean())
        for name, v in (("right", y), ("wrong", ~y), ("wrong_kept", ~y & ~esc), ("right_escalated", y & esc), ("wrong_escalated", ~y & esc)): c[name] += int(v.sum())
        f = ~np.isnan(D["big"][lab][k + 1]) & ~m; b += list(D["big"][lab][k + 1][f]); s += list(T[lab][k + 1][f].astype(float)); e += list(T["min"][k + 1][f] < TH[k + 1])
    b, s, e = map(np.array, (b, s, e))
    out["by_rule"][lab] = {**c, "mean_wrong_kept_share": mean(share), "mean_hidden_accuracy": mean([x["hidden_accuracy"] for x in r]), "mean_seen_accuracy_nine": mean([x["seen_accuracy_nine_models"] for x in r]),
        "mean_big_accuracy": mean([x["big_accuracy"] for x in r]), "mean_cascade_accuracy": mean([x["cascade_accuracy"] for x in r]), "mean_random_same_rate_accuracy": mean([x["random_same_rate_accuracy"] for x in r]),
        "cascade_minus_random": tint([x["cascade_accuracy"] - x["random_same_rate_accuracy"] for x in r])}
    out["familiar"][lab] = {"answers_of_the_big_model": len(b), "big": mean(b), "small": mean(s), "cascade": mean(np.where(e, b, s))}
out["rate_of_sym_any_repo_under_the_nine"] = sorted(round(100 * float(RT[j + 1, 1]), 1) for j in range(10) if j != 1)
hid = [100 * x["rate_hidden"] for x in R["primary"]["per_kind"].values()]; out["kinds_over_20_and_over_50_when_hidden"] = [sum(x > 20 for x in hid), sum(x > 50 for x in hid)]
big = {k: [x["pred"] for x in read_jsonl(P / f"raw/big/hide_{k}/test.jsonl") if x["rid"].startswith(k + "-")] for k in ("file_named", "case_exact_no_tests")}
out["big_answers_with_the_filter"] = {"file_named type:": sum("type:" in x for x in big["file_named"]), "case_exact_no_tests case:": sum("case:" in x for x in big["case_exact_no_tests"])}
# one big-model answer passes the main rule only because the frozen code counts a bare | as a plain word
k = KINDS.index("or_terms"); test = read_jsonl(P / "data/test.jsonl"); i = next(i for i, x in enumerate(test) if x["rid"] == "or_terms-0297#0")
assert D["big"]["filters"][k + 1, i] == 1 and T["min"][k + 1, i] < TH[k + 1]
out["mean_cascade_accuracy_without_the_bare_bar_answer"] = round(out["by_rule"]["filters"]["mean_cascade_accuracy"] - 100 / int((T["kind"] == k).sum()) / 10, 3)
Q = pathlib.Path(os.path.expanduser("~/Work/sleuth/eval/qmodel")); seen = {(x["nl"], x["gold"]) for f in Q.glob("*.jsonl") for x in read_jsonl(f)}          # the public pilot, read only
hit = [x["kind"] for x in test if (x["nl"], x["gold"]) in seen]; out["test_requests_already_answered_by_pilot_models"] = {"all": len(hit), "or_terms": hit.count("or_terms"), "other_kinds": len(hit) - hit.count("or_terms")}
# the primary number without any request that a pilot model had answered; nine kinds are left
fresh = np.array([(x["nl"], x["gold"]) not in seen for x in test]); esc = np.array([T["min"][m] < TH[m] for m in range(len(KINDS) + 1)]); rises = []
for j in range(len(KINDS)):
    ids = fresh & (T["kind"] == j)
    if ids.any(): rises.append(100 * (esc[j + 1, ids].mean() - np.mean([esc[o + 1, ids].mean() for o in range(len(KINDS)) if o != j])))
half = 2.306004 * np.std(rises, ddof=1) / len(rises) ** .5; assert len(rises) == 9
out["mean_rise_without_the_146"] = {"n_kinds": 9, "mean": round(float(np.mean(rises)), 3), "lo": round(float(np.mean(rises) - half), 3), "hi": round(float(np.mean(rises) + half), 3)}
json.dump(out, open(H / "derived.json", "w"), indent=1); print(json.dumps(out, indent=1))
