"""Numbers worked out AFTER the run and after the review of the paper. Not planned, and not part of the independent recheck in REPORT.md.
Reads raw/ and results/simulation.json, uses the statistics in mystats.py of this folder. Writes after_run.json only.
   ../../_env/.venv/bin/python after_run.py        (from this folder)"""
import json, pathlib
import numpy as np
from scipy import stats as st
from mystats import two_group
H = pathlib.Path(__file__).resolve().parent; RAW = H.parent / "raw"
jl = lambda p: [json.loads(l) for l in open(p)]
out = {"made": "30 December 2026, after the run and after the review of the paper; not planned"}

def hits(ds, s):
    F = jl(RAW / ds / "facts.jsonl"); B = {r["id"]: r["res"] for r in jl(RAW / ds / (("dense" if s == "dense" else "bm25") + ".jsonl"))}
    h = lambda x, c: float(all(r and r <= 5 for r in B[x["id"]][f"{s}|{c}"]["gold_rank"].values()))
    N, O = [x for x in F if x["named"]], [x for x in F if not x["named"]]
    return N, O, *(np.array(v) for v in ([h(x, "orig") for x in N], [h(x, "name_deleted") for x in N], [h(x, "orig") for x in O]))

# 1. chance of a miss on Loc-Bench with the standard error that was seen, for the true rests used in the simulation
N, O, a, d, o = hits("loc", "bm25"); r = two_group(d, [x["repo"] for x in N], o, [x["repo"] for x in O]); q = st.t.ppf(.975, r["df"])
rows = [x for x in json.load(open(H.parent / "results" / "simulation.json"))["rows"] if x["set"] == "loc"]; true = [x["truth_new"] for x in rows if x["shift"] > 0]
miss = {str(t): round(float(st.nct.cdf(q, r["df"], t / r["se"]) - st.nct.cdf(-q, r["df"], t / r["se"])), 4) for t in true}
out["miss"] = {"rest": round(r["est"], 5), "se": round(r["se"], 5), "df": round(r["df"], 2), "width": round(r["hi"] - r["lo"], 5), "simulated_widths": sorted(x["cr2_width"] for x in rows), "miss_by_true_rest": miss, "lowest": min(miss.values()), "highest": max(miss.values())}

# 2. BM25 minus dense on the same Verified issues, CR2
N, O, a, d, o = hits("verified", "bm25"); _, _, a2, d2, o2 = hits("verified", "dense"); c1, c0 = [x["repo"] for x in N], [x["repo"] for x in O]
for k, y1, y0 in (("rest", d - d2, o - o2), ("gap", a - a2, o - o2)):
    r = two_group(y1, c1, y0, c0); out[f"verified_bm25_minus_dense_{k}"] = {"est": round(r["est"], 5), "lo": round(r["lo"], 5), "hi": round(r["hi"], 5), "df": round(r["df"], 2)}

# 3. issues with more than one, and with more than five, gold files
for ds in ("loc", "verified", "gots"):
    F = jl(RAW / ds / "facts.jsonl"); n = lambda g, k: sum(len(x["gold"]) > k for x in F if x["named"] == g)
    out[f"{ds}_gold_files"] = {"more_than_one_named": n(True, 1), "more_than_one_other": n(False, 1), "more_than_five": n(True, 5) + n(False, 5)}
json.dump(out, open(H / "after_run.json", "w"), indent=1); print(json.dumps(out, indent=1))
