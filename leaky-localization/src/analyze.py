"""Read raw/<set>/{facts,bm25,dense}.jsonl and write results.json and tables.md. Reads nothing else.

  python src/analyze.py [--raw raw] [--out results] [--sets loc verified gots]
  python src/analyze.py --gates       # after BM25, before the GPU steps: prints pass or fail only, never a score; exit code 4 on a failed gate
"""
import argparse, json, os
import numpy as np
from common import read_jsonl, p, PLACEBO_SEEDS
from stats import *

K = 5; RRF = 60; NB = 10000
PRIMARY = "loc"            # Loc-Bench V1, BM25. Verified is the second set, Go/TypeScript is exploratory
PRIMARY_CI = "cr2_ci"      # chosen in src/simulate.py on made-up outcomes, before any ranking of Loc-Bench or Verified
HAS_DENSE = ("verified", "gots")
GATES = {"named_issues_min": 60, "other_issues_min": 100, "name_matcher_any5_original_min": 0.50, "name_matcher_any5_deleted_max": 0.0, "bm25_acc5_original_min": 0.30}

def hits(rec):
    r = list(rec["gold_rank"].values()); ok = [x for x in r if x]
    return float(all(x and x <= K for x in r)), float(any(x and x <= K for x in r)), 1 / min(ok) if ok else 0.0      # all gold in top 5, any gold in top 5, reciprocal rank

def fuse(a, b, gold):
    """Reciprocal rank fusion of two top-100 lists, constant 60."""
    s = {}
    for r in (a, b):
        for i, f in enumerate(r["top"]): s[f] = s.get(f, 0) + 1 / (RRF + i + 1)
    o = sorted(s, key=lambda f: (-s[f], f)); pos = {f: i + 1 for i, f in enumerate(o)}
    return {"gold_rank": {g: pos.get(g) for g in gold}}

def r3(x): return None if x is None else round(float(x), 4)
def ci(b): lo, hi = pct(b); return [[r3(l), r3(h)] for l, h in zip(np.atleast_1d(lo), np.atleast_1d(hi))]

def contrast(Y, sys, named, repo, m=0, nb=NB, cond="name_deleted"):
    y0, y1 = Y[sys, "orig"][:, m], np.where(named, Y[sys, cond][:, m], Y[sys, "orig"][:, m])
    e = parts(y0, y1, named); b, red = repo_bootstrap(y0, y1, named, repo, nb); ib = issue_bootstrap(y0, y1, named, nb); c = cr2_rest(y0, y1, named, repo); G = len(np.unique(repo))
    gapfit = cr2(y0.astype(float), np.c_[np.ones(len(y0)), named], repo, np.array([0., 1.])); efffit = cr2((y0 - y1)[named], np.ones((named.sum(), 1)), repo[named], np.array([1.]))
    R, I = ci(b), ci(ib); out = {"n_named": int(named.sum()), "n_other": int((~named).sum()), "repos": G, "all": r3(y0.mean()), "named": r3(y0[named].mean()), "other": r3(y0[~named].mean()), "named_deleted": r3(y1[named].mean()), "bootstrap_redrawn": red}
    for i, k in enumerate(("gap", "effect", "rest")):
        f = (gapfit, efffit, c)[i]; out[k] = {"est": r3(e[i]), "repo_ci": R[i], "issue_ci": I[i], "cr2_ci": [r3(f["lo"]), r3(f["hi"])], "cr2_df": r3(f["df"]), "cr2_p": f["p"], "boot_p": boot_p(b[:, i])}
    if m < 2: out["lost"], out["gained"] = int((y0 > y1)[named].sum()), int((y0 < y1)[named].sum())
    # the same thing in units of the whole benchmark score
    out["score_drop_if_filtered"] = r3(y0.mean() - y0[~named].mean()); out["score_drop_if_deleted"] = r3(y0.mean() - y1.mean())
    # the same comparison inside repositories, and the part of the pooled rest that is only the mix of repositories
    f = cr2_within(y0, y1, named, repo) if any(len(set(named[repo == r])) == 2 for r in np.unique(repo)) else None
    if f: out["rest_within_repo"] = {"est": r3(f["est"]), "cr2_ci": [r3(f["lo"]), r3(f["hi"])], "cr2_df": r3(f["df"])}; out["repo_mix_part"] = r3(e[2] - f["est"])
    if (sys, "frame_deleted") in Y:        # key secondary: gold frames and copied source lines deleted from all issues
        z = Y[sys, "frame_deleted"][:, m]; k = cr2(z, np.c_[np.ones(len(z)), named], repo, np.array([0., 1.]))
        out["rest_frame_deleted"] = {"named": r3(z[named].mean()), "other": r3(z[~named].mean()), "est": r3(k["est"]), "cr2_ci": [r3(k["lo"]), r3(k["hi"])], "cr2_df": r3(k["df"]), "rest_minus_this": r3(e[2] - k["est"])}
    out["effect_reading"] = f"the 95% interval allows a drop of up to {max(0, 100 * out['effect']['cr2_ci'][1]):.1f} points when the name is deleted"
    w = within_repo(y0, y1, named, repo)
    if w: out["equal_weight_per_repo"] = {"repos": w["repos"], **{k: {"est": r3(w["est"][i]), "t_ci": [r3(w["lo"][i]), r3(w["hi"][i])]} for i, k in enumerate(("gap", "effect", "rest"))}, "per_repo": {r: [r3(x) for x in v] for r, v in w["per_repo"].items()}}
    return out

def verdict(x):
    lo, hi = x["rest"]["primary_ci"]
    return "above 0: filtering overstates what the name itself is worth" if lo > 0 else "below 0: filtering understates what the name is worth" if hi < 0 else "covers 0: a difference between the two methods was not shown"

def narrow(x):
    """Fixed sentence for the interval that is about these repositories only."""
    lo, hi = x["rest"]["issue_ci"]; a, b = x["rest"]["primary_ci"]
    if (lo > 0 or hi < 0) and a <= 0 <= b: return "Among the issues of these repositories the two methods differ, but this data does not show that the difference carries over to other repositories."
    return "The interval for these repositories only gives the same reading." if (lo > 0, hi < 0) == (a > 0, b < 0) else "The interval for these repositories only covers 0, while the primary interval does not. The primary reading stays, and the abstract says that the two differ."

def one_set(raw, ds, nb, need_dense=True):
    F = read_jsonl(f"{raw}/{ds}/facts.jsonl"); res = {r["id"]: dict(r["res"]) for r in read_jsonl(f"{raw}/{ds}/bm25.jsonl")}; ids = [f["id"] for f in F]
    assert len(set(ids)) == len(ids) and set(res) == set(ids), f"{ds}: BM25 rankings missing for {len(set(ids) - set(res))} issues"
    dense = {r["id"]: r["res"] for r in read_jsonl(f"{raw}/{ds}/dense.jsonl")}; systems = ["bm25"]
    assert dense or not need_dense or ds not in HAS_DENSE, f"{ds}: no dense rankings, run embed.py and rank_dense.py"
    if dense:
        assert set(dense) == set(ids), f"{ds}: dense rankings incomplete"; systems += ["dense", "hybrid"]
        for f in F:
            res[f["id"]] |= dense[f["id"]]
            for c in ("orig", "name_deleted", "frame_deleted"): res[f["id"]][f"hybrid|{c}"] = fuse(res[f["id"]][f"bm25|{c}"], res[f["id"]][f"dense|{c}"], f["gold"])
    named = np.array([f["named"] for f in F]); repo = np.array([f["repo"] for f in F]); col = lambda k, fn=np.array: np.array([f.get(k) or 0 for f in F])
    Y = {}
    for k in sorted({k for r in res.values() for k in r}):
        s, c = k.split("|"); Y[s, c] = np.array([hits(res[i][k]) if k in res[i] else (np.nan,) * 3 for i in ids])
    for s in {s for s, _ in Y}: assert (Y[s, "orig"][~named] == Y[s, "name_deleted"][~named]).all(), "an issue without the name changed"
    out = {"issues": len(F), "named": int(named.sum()), "other": int((~named).sum()), "main": {}, "secondary": {}}
    for s in systems:
        x = out["main"][s] = contrast(Y, s, named, repo, 0, nb); x["rest"]["primary_ci"] = x["rest"][PRIMARY_CI]; x["reads_as"] = verdict(x); x["these_repositories_only"] = narrow(x)
    S = out["secondary"]
    for s in ("bm25_path10", "bm25_path40", "bm25_binary"): S[s] = contrast(Y, s, named, repo, 0, nb)
    for s in systems: S[f"{s}_any_gold_in_top5"] = contrast(Y, s, named, repo, 1, nb); S[f"{s}_reciprocal_rank"] = contrast(Y, s, named, repo, 2, nb)
    nm = "name_matcher"; S["name_matcher"] = {f"{g}_{c}_{t}": r3(Y[nm, c][k, i].mean()) for g, k in (("named", named), ("other", ~named)) for c in ("orig", "name_deleted") for i, t in enumerate(("acc5", "any5"))}
    one = np.array([len(f["gold"]) == 1 for f in F]); uniq = col("unique_pointer").astype(bool); trace = np.array([bool(f["stem_left"] or f["symbols_left"]) for f in F])
    for s in systems:
        for lab, keep in (("one_gold_file", one), ("name_points_to_one_file", ~named | uniq), ("no_stem_or_gold_symbol_left", ~trace), ("no_module_path_left", ~col("module_left").astype(bool)), ("no_gold_line_left", ~col("gold_line_left").astype(bool)), ("no_traceback", ~col("has_traceback").astype(bool)), ("without_init_only", ~named | np.array([any(not g.endswith("__init__.py") for g in f["gold_mentions"]) for f in F]))):
            if (named & keep).sum() >= 5 and (~named & keep).sum() >= 5: S[f"{s}_{lab}"] = contrast({k: v[keep] for k, v in Y.items() if k[0] == s}, s, named[keep], repo[keep], 0, nb)
        if ds == "loc":
            for lab, keep in (("bug_reports_only", np.array([f.get("category") == "Bug Report" for f in F])), ("without_repos_in_verified", ~col("repo_in_verified").astype(bool))):
                if (named & keep).sum() >= 5 and (~named & keep).sum() >= 5: S[f"{s}_{lab}"] = contrast({k: v[keep] for k, v in Y.items() if k[0] == s}, s, named[keep], repo[keep], 0, nb)
        S[f"{s}_leave_one_repo_out"] = {str(r): [r3(v) for v in parts(Y[s, "orig"][repo != r, 0], Y[s, "name_deleted"][repo != r, 0], named[repo != r])] for r in np.unique(repo) if named[repo != r].any() and (~named[repo != r]).any()}
    # controls, each averaged over 5 seeds inside an issue, on the issues where that control exists
    for s in [x for x in systems if x != "hybrid"]:
        for c in ("other_name_deleted", "random_words_deleted"):
            A = np.stack([Y[s, f"{c}_s{k}"][:, 0] if (s, f"{c}_s{k}") in Y else np.full(len(F), np.nan) for k in PLACEBO_SEEDS], 1); k = named & ~np.isnan(A).any(1)
            if k.sum() < 5: continue
            y0 = Y[s, "orig"][k, 0]; dn = y0 - Y[s, "name_deleted"][k, 0]; dc = y0 - A[k].mean(1); rng = np.random.default_rng(3); rr = np.unique(repo[k]); g = [np.where(repo[k] == r)[0] for r in rr]
            B = []
            for _ in range(min(nb, 4000)): i = np.concatenate([g[j] for j in rng.integers(0, len(rr), len(rr))]); B.append((dn[i].mean(), dc[i].mean(), (dn - dc)[i].mean()))
            C = ci(np.array(B)); S[f"{s}_vs_{c}"] = {"issues": int(k.sum()), "drop_name": [r3(dn.mean()), C[0]], "drop_control": [r3(dc.mean()), C[1]], "name_minus_control": [r3((dn - dc).mean()), C[2]]}
        # the frame lines against as many other lines, on the issues where both exist; the name is deleted in both, so these are drops beyond the name
        A = np.stack([Y[s, f"other_lines_deleted_s{k}"][:, 0] if (s, f"other_lines_deleted_s{k}") in Y else np.full(len(F), np.nan) for k in PLACEBO_SEEDS], 1); has = ~np.isnan(A).any(1); base = Y[s, "name_deleted"][:, 0]
        S[f"{s}_frame_lines_vs_other_lines"] = {g: {"issues": int((has & k).sum()), "drop_frame_lines": r3((base - Y[s, "frame_deleted"][:, 0])[has & k].mean()), "drop_other_lines": r3((base - A.mean(1))[has & k].mean())} for g, k in (("named", named), ("other", ~named)) if (has & k).any()}
        Z = Y[s, "name_symbols_deleted"][:, 0]; y0 = Y[s, "orig"][:, 0]
        S[f"{s}_name_and_symbols"] = {"named": r3(Z[named].mean()), "other": r3(Z[~named].mean()), "drop_named": r3((y0 - Z)[named].mean()), "drop_other": r3((y0 - Z)[~named].mean()), "gap_after": r3(Z[named].mean() - Z[~named].mean())}
    if ds != "gots":
        g = {"named_issues": [int(named.sum()), int(named.sum()) >= GATES["named_issues_min"]], "other_issues": [int((~named).sum()), int((~named).sum()) >= GATES["other_issues_min"]],
             "name_matcher_uses_the_name": [S["name_matcher"]["named_orig_any5"], S["name_matcher"]["named_orig_any5"] >= GATES["name_matcher_any5_original_min"]],
             "name_is_gone_after_deletion": [S["name_matcher"]["named_name_deleted_any5"], S["name_matcher"]["named_name_deleted_any5"] <= GATES["name_matcher_any5_deleted_max"]],
             "bm25_works": [out["main"]["bm25"]["all"], out["main"]["bm25"]["all"] >= GATES["bm25_acc5_original_min"]]}
        out["gates"] = {k: {"value": v[0], "pass": bool(v[1])} for k, v in g.items()}; out["gates_all_pass"] = all(v["pass"] for v in out["gates"].values())
    return out

def tables(R):
    L = []
    for ds, x in R["sets"].items():
        L += [f"## {ds}: {x['issues']} issues, {x['named']} named, {x['other']} other", ""]
        L += ["Headline, all intervals CR2:", "", "| system | gap (filter) | effect (delete the name) | rest | rest inside repositories | rest, frames and copied lines deleted from all issues |", "|---|---|---|---|---|---|"]
        g = lambda c: f"{c['est']:.3f} [{c['cr2_ci'][0]:.3f}, {c['cr2_ci'][1]:.3f}]" if c else ""
        L += [f"| {s} | {g(m['gap'])} | {g(m['effect'])} | {g(m['rest'])} | {g(m.get('rest_within_repo'))} | {g(m.get('rest_frame_deleted'))} |" for s, m in x["main"].items()] + [""] + [f"- {s}: {m['reads_as']}. {m['these_repositories_only']} Effect: {m['effect_reading']}." for s, m in x["main"].items()] + [""]
        if "gates" in x: L += ["| gate | value | pass |", "|---|---|---|"] + [f"| {k} | {v['value']} | {'yes' if v['pass'] else 'NO'} |" for k, v in x["gates"].items()] + [""]
        L += ["| system | all | named | other | named, name deleted | gap | effect | gap minus effect | lost/gained |", "|---|---|---|---|---|---|---|---|---|"]
        f = lambda c, k="cr2_ci": f"{c['est']:.3f} [{c[k][0]:.3f}, {c[k][1]:.3f}]"
        for s, m in list(x["main"].items()) + [(k, v) for k, v in x["secondary"].items() if isinstance(v, dict) and "rest" in v]:
            L.append(f"| {s} | {m['all']:.3f} | {m['named']:.3f} | {m['other']:.3f} | {m['named_deleted']:.3f} | {f(m['gap'])} | {f(m['effect'])} | {f(m['rest'])} | {m.get('lost','')}/{m.get('gained','')} |")
        L += ["", "Interval check for gap minus effect:", "", "| system | CR2 | repo bootstrap | issue bootstrap | equal weight per repo |", "|---|---|---|---|---|"]
        for s, m in x["main"].items():
            e = m.get("equal_weight_per_repo"); L.append(f"| {s} | {f(m['rest'])} | {f(m['rest'],'repo_ci')} | {f(m['rest'],'issue_ci')} | {f(e['rest'],'t_ci') if e else ''} |")
        L += ["", "Controls:", ""] + [f"- {k}: {json.dumps(v)}" for k, v in x["secondary"].items() if "_vs_" in k and "rest" not in v or "symbols" in k and "rest" not in v or k == "name_matcher"] + [""]
    return "\n".join(L)

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--raw", default=p("raw")); ap.add_argument("--out", default=p("results")); ap.add_argument("--sets", nargs="+", default=["loc", "verified", "gots"]); ap.add_argument("--gates", action="store_true"); ap.add_argument("--no-dense", action="store_true"); ap.add_argument("--nb", type=int, default=NB); a = ap.parse_args(argv)
    if set(a.sets) - {"gots"} and a.raw == p("raw"):
        from freeze import check; check()
    if a.gates:                                  # no score is printed here
        bad = []
        for d in ("loc", "verified"):
            for k, v in one_set(a.raw, d, 50, need_dense=False)["gates"].items(): print(d, k, "pass" if v["pass"] else "FAIL"); bad += [] if v["pass"] else [f"{d}:{k}"]
        if bad: print("GATE FAILED:", ", ".join(bad), "- PROTOCOL.md section 8 says what to do"); raise SystemExit(4)
        return None
    R = {"sets": {d: one_set(a.raw, d, a.nb, need_dense=not a.no_dense) for d in a.sets}}
    if PRIMARY in R["sets"]: v = R["sets"][PRIMARY]; R["primary"] = {"what": "BM25, Loc-Bench V1, Acc@5: (named minus other) minus (drop when the name is deleted from the named issues)", **v["main"]["bm25"]["rest"], "reads_as": v["main"]["bm25"]["reads_as"], "these_repositories_only": v["main"]["bm25"]["these_repositories_only"], "key_secondary_rest_frame_deleted": v["main"]["bm25"]["rest_frame_deleted"], "gap": v["main"]["bm25"]["gap"], "effect": v["main"]["bm25"]["effect"], "effect_reading": v["main"]["bm25"]["effect_reading"], "gates_all_pass": v["gates_all_pass"]}
    os.makedirs(a.out, exist_ok=True); json.dump(R, open(f"{a.out}/results.json", "w"), indent=1); open(f"{a.out}/tables.md", "w").write(tables(R)); return R

if __name__ == "__main__" and main(): print(open(p("results", "tables.md")).read())
