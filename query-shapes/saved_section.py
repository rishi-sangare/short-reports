"""Grammar and precision section. No new model runs: it rescores the prediction
files saved in the source project (copied to saved/qmodel) with an uncapped
search and the frozen canonicaliser. Writes results_saved.json and tables_saved.md.
These files had been looked at before the plan was written."""
import collections, json, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.stats import beta, binomtest
from build import HERE, load, zoekt
from canon import canon, has_op, split

CELLS = [("bf16-grammar", "bf16", "permissive grammar"), ("q8-nogrammar", "Q8", "no grammar"), ("q8-grammar-v2", "Q8", "permissive grammar"),
         ("q8-grammar", "Q8", "strict grammar"), ("q4-grammar", "Q4_K_M", "permissive grammar"), ("lora-1.5b-step500", "bf16 (MLX)", "no grammar")]


def top_or(q):
    """A bare 'or' outside brackets and quotes."""
    try:
        return "or" in split(q)
    except ValueError:
        return False


def main():
    D = {n: load(f"{HERE}/saved/qmodel/{n}.jsonl") for n, _, _ in CELLS}
    base = D["q8-nogrammar"]
    assert all([(r["id"], r["nl"], r["gold"]) for r in R] == [(r["id"], r["nl"], r["gold"]) for r in base] for R in D.values())
    qs = sorted({r[k] for R in D.values() for r in R for k in ("pred", "gold")} - {""})
    with ThreadPoolExecutor(8) as ex:
        F = dict(zip(qs, ex.map(zoekt, qs)))
    F[""] = (False, [])
    isor = np.array([r["id"].startswith("or_") for r in base])
    gid = {g: i for i, g in enumerate(dict.fromkeys(r["gold"] for r in base))}
    grp = np.array([gid[r["gold"]] for r in base])
    same, res = {}, {"rows": len(base), "distinct_queries": len(gid), "seen_rows": int((~isor).sum()), "or_rows": int(isor.sum()), "cells": {}, "pairs": {},
                     "gold_over_20_files": sum(len(F[g][1]) > 20 for g in gid), "gold_over_200_files": sum(len(F[g][1]) > 200 for g in gid)}
    for n, prec, gr in CELLS:
        ok = np.array([F[r["pred"]][0] and F[r["pred"]][1] == F[r["gold"]][1] for r in D[n]])
        val = np.array([F[r["pred"]][0] for r in D[n]])
        ex_ = np.array([canon(r["pred"]) == canon(r["gold"]) for r in D[n]])
        same[n] = ok
        res["cells"][n] = {"precision": prec, "decoding": gr, "invalid": int((~val).sum()), "valid_but_wrong": int((val & ~ok).sum()), "same_files": int(ok.sum()),
                           "same_files_seen": int(ok[~isor].sum()), "same_files_or": int(ok[isor].sum()), "exact_seen": int(ex_[~isor].sum()), "exact_or": int(ex_[isor].sum()),
                           "or_rows_with_any_or": int(sum(has_op(canon(r["pred"]), "or") for r, o in zip(D[n], isor) if o)), "top_level_or": sum(top_or(r["pred"]) for r in D[n])}
    rng = np.random.default_rng(0)
    for a, b, what in (("q8-nogrammar", "q8-grammar-v2", "adding the permissive grammar at Q8"), ("q8-nogrammar", "q8-grammar", "adding the strict grammar at Q8"),
                       ("bf16-grammar", "q8-grammar-v2", "bf16 to Q8, permissive grammar"), ("bf16-grammar", "q4-grammar", "bf16 to Q4, permissive grammar")):
        d = same[b].astype(int) - same[a].astype(int)
        gain, loss = int((d == 1).sum()), int((d == -1).sum())
        sums, cnt = np.bincount(grp, d, len(gid)), np.bincount(grp, minlength=len(gid))
        bs = []
        for _ in range(10000):
            i = rng.integers(0, len(gid), len(gid))
            bs.append(sums[i].sum() / cnt[i].sum())
        res["pairs"][f"{a} -> {b}"] = {"what": what, "outputs_changed": sum(x["pred"] != y["pred"] for x, y in zip(D[a], D[b])), "gained": gain, "lost": loss,
                                       "difference": round(float(d.mean()), 5), "ci95_by_query": [round(float(x), 5) for x in np.quantile(bs, [.025, .975])],
                                       "mcnemar_p_rows": round(binomtest(gain, gain + loss).pvalue, 4) if gain + loss else 1.0}
    P = [i for i, r in enumerate(base) if top_or(r["pred"])]
    A, B = [D["q8-nogrammar"][i] for i in P], [D["q8-grammar"][i] for i in P]
    nq = len({r["gold"] for r in A})
    k = sum(canon(r["pred"]) == canon(r["gold"]) for r in B)
    up = lambda n: round(float(beta.ppf(0.975, 1, n)), 4)   # exact upper bound for 0 of n
    res["or_probe"] = {"rows": len(P), "distinct_queries": nq, "changed_by_strict_grammar": sum(a["pred"] != b["pred"] for a, b in zip(A, B)),
                       "exact_after": k, "same_files_before": int(sum(same["q8-nogrammar"][i] for i in P)), "same_files_after": int(sum(same["q8-grammar"][i] for i in P)),
                       "found_files_before": sum(bool(F[r["pred"]][1]) for r in A), "found_files_after": sum(bool(F[r["pred"]][1]) for r in B),
                       "median_min_logprob_before": round(float(np.median([r["min_logprob"] for r in A])), 3), "median_min_logprob_after": round(float(np.median([r["min_logprob"] for r in B])), 3),
                       "upper95_rows_if_zero": up(len(P)) if k == 0 else None, "upper95_queries_if_zero": up(nq) if k == 0 else None,
                       "examples": [{"request": a["nl"], "gold": a["gold"], "no_grammar": a["pred"], "strict": b["pred"]} for a, b in list(zip(A, B))[:5]]}
    res["invalid_outputs"] = {n: [r["pred"][:160] for r in D[n] if not F[r["pred"]][0]] for n, _, _ in CELLS}
    json.dump(res, open(HERE + "/results_saved.json", "w"), indent=1)
    L = ["## Saved files, rescored on full result sets", "", f"{res['rows']} requests for {res['distinct_queries']} distinct queries; {res['seen_rows']} on shapes seen in training, {res['or_rows']} on the held-out 'or' shape.", "",
         "| Precision | Decoding | Invalid | Valid but wrong | Same files, seen shapes | Same files, 'or' shape | Exact, seen | Exact, 'or' |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {c['precision']} | {c['decoding']} | {c['invalid']} | {c['valid_but_wrong']} | {c['same_files_seen']} | {c['same_files_or']} | {c['exact_seen']} | {c['exact_or']} |" for c in res["cells"].values()]
    L += ["", "| Change | Outputs changed | Gained | Lost | Difference, points | 95% interval, by query | McNemar p, rows |", "|---|---|---|---|---|---|---|"]
    L += [f"| {c['what']} | {c['outputs_changed']} | {c['gained']} | {c['lost']} | {100*c['difference']:.2f} | {100*c['ci95_by_query'][0]:.2f} to {100*c['ci95_by_query'][1]:.2f} | {c['mcnemar_p_rows']} |" for c in res["pairs"].values()]
    open(HERE + "/tables_saved.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L)); print(json.dumps(res["or_probe"], indent=1)); print({k: v for k, v in res.items() if k.startswith("gold")}, res["invalid_outputs"])


if __name__ == "__main__":
    main()
