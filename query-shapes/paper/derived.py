"""Counts and examples for the text that no other file holds. Reads ../data, ../raw and ../results.json, writes derived.json. Written after the results were known.
../../_env/.venv/bin/python derived.py"""
import collections, json, pathlib, re, sys; sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B))
from canon import canon, clauses, has_op, op_right
J = lambda p: json.loads((B / p).read_text()); L = lambda p: [json.loads(x) for x in (B / p).read_text().splitlines()]
T = {r["rid"]: r for r in L("data/test.jsonl")}
first = lambda s: next((x.strip() for x in s.splitlines() if x.strip() and not x.strip().startswith("```")), "").strip("`").strip()
names = lambda g: re.findall(r"[A-Za-z0-9_]{6,}", re.sub(r"(repo|file):\S+", "", g["query"]))
out = {}
# requests: how many texts the script checked and turned down
c = collections.Counter()
for v in J("data/MANIFEST.json")["request_checks"].values(): c.update(v)
out["requests"] = {"checked": sum(c.values()), "rejected": sum(c.values()) - c["ok"], "rejected_share": 1 - c["ok"] / sum(c.values()), "reasons": dict(c), "raw_rows": len(L("data/requests_raw.jsonl"))}
# slots of the 2,000 training rows that held repair examples, all operators together
s = collections.defaultdict(list)
for f in sorted((B / "raw/meta").glob("*-d*-s*.json")):
    m = json.loads(f.read_text()); s[str(m["run"]["dose"])].append(sum(m["repair_slots"].values()))
out["slots"] = {k: {"low": min(v), "high": max(v), "runs": len(v)} for k, v in s.items()}
out["runs_trained"] = sum(len(v) for v in s.values()); out["mlx"] = sorted({json.loads(f.read_text())["mlx"] for f in (B / "raw/meta").glob("*.json")})
# examples: the first answer in seed 0, in the order of the test file, that shows the pattern
def lang_as_repo(g, p, cp, cg): return g["op"] == "lang" and not has_op(cp, "lang") and re.search(r"repo:\^?(go|golang|typescript|ts)\$?", p, re.I)
def two_of_three(g, p, cp, cg): return g["frame"] == "or_U_three_repo" and sum(n in p for n in names(g)) == 2
def repo_dropped(g, p, cp, cg):
    r = lambda c: {x for x in clauses(c) if x[0] == "repo"}
    return g["op"] == "lang" and has_op(cp, "lang") and op_right(cp, cg, "lang") and cp != cg and r(cg) - r(cp)
def one_of_two(g, p, cp, cg): return g["frame"].startswith("or_U_symsym") and sum(n in p for n in names(g)) == 1
P = {"language as repository": (lang_as_repo, "one"), "third name dropped": (two_of_three, "spread"), "repository dropped": (repo_dropped, "spread"), "one of two definitions dropped": (one_of_two, "spread")}
out["patterns"] = {}
for name, (test, show) in P.items():
    e = {}
    for arm in ("spread", "one"):
        k = n = 0
        for seed in range(8):
            for r in L(f"raw/preds/{arm}-d40-s{seed}.jsonl"):
                g = T[r["rid"]]
                if "_U_" not in g["frame"]: continue
                p = first(r["raw"]); cp, cg = canon(p), canon(g["query"])
                if cp[0] == "bad" or not test(g, p, cp, cg): continue
                k += 1
                if arm == show and seed == 0 and "example" not in e: e["example"] = {"run": f"{arm}-d40-s0", "rid": r["rid"], "request": g["request"], "gold": g["query"], "answer": p}
        e[arm] = k
    out["patterns"][name] = e
sy = [f for f in ("or_U_symsym_repo", "or_U_symsym_dir_repo")]
out["symsym_answers_per_arm"] = 8 * sum(g["frame"] in sy for g in T.values())
# ---- added after the three reviews of the paper (the review notes), all exploratory
import numpy as np; from scipy import stats as st; from frames import OPS, REPAIR, UNSEEN
R, FS = J("results.json"), J("raw/filesets.json"); test = L("data/test.jsonl")
strict = lambda raw: raw.strip().splitlines()[0].strip().strip("`") if raw.strip() else ""            # the first line as analyze.py takes it
def scored(run):
    ans = {r["rid"]: strict(r["raw"]) for r in L(f"raw/preds/{run}.jsonl")}
    for g in test:
        q = ans[g["rid"]]; c, w = canon(q), canon(g["query"]); i, j = FS.get(q), FS.get(g["query"]); bad = c[0] == "bad"
        yield {"rid": g["rid"], "frame": g["frame"], "op": g["op"], "answer": q, "bad": bad, "ok": c == w, "valid": bool(i and i[0]), "uses": not bad and bool(g["op"]) and has_op(c, g["op"]),
               "clause": not bad and bool(g["op"]) and op_right(c, w, g["op"]), "same": bool(i and j and i[0] and i[1:] == j[1:])}
S = {a: [list(scored(f"{a}-d40-s{s}")) for s in range(8)] for a in ("spread", "one")} | {"zero": [list(scored(f"zero-d0-s{s}")) for s in range(4)]}
flat = lambda a: [(s, r) for s, rows in enumerate(S[a]) for r in rows]; mean = lambda v: float(np.mean(list(v))); uns = lambda r: "_U_" in r["frame"]
trained = lambda op, seed: list(REPAIR[op])[(seed + OPS.index(op)) % 4]
rep = [(s, r) for s, r in flat("one") if r["op"] and not uns(r)]; away = [r for s, r in rep if r["frame"] != trained(r["op"], s)]
# operator clause right in the one-frame arm: its own repair frame, and the other three
out["repair_clause"] = {"own": mean(r["clause"] for s, r in rep if r["frame"] == trained(r["op"], s)), "other": mean(r["clause"] for r in away), **{f"other_{o}": mean(r["clause"] for r in away if r["op"] == o) for o in OPS}}
# same files as the right query, unseen frames, by operator
out["same_files"] = {a: {o: mean(r["same"] for _, r in flat(a) if uns(r) and r["op"] == o) for o in OPS} for a in S}
# the nine unseen frames: share of the gain from the two largest, and a rough t interval that treats the nine as drawn at random
fr = {f: mean(r["ok"] for _, r in flat("spread") if r["frame"] == f) - mean(r["ok"] for _, r in flat("one") if r["frame"] == f) for o in OPS for f in UNSEEN[o]}
v = np.array(list(fr.values())); h = float(st.t.ppf(.975, 8) * v.std(ddof=1) / 3); top = sorted(fr, key=fr.get)[-2:]
out["unseen_frames"] = {"differences": fr, "two_largest": top, "share_of_two_largest": sum(fr[f] for f in top) / float(v.sum()), "random_frames": {"diff": float(v.mean()), "lo": float(v.mean()) - h, "hi": float(v.mean()) + h, "df": 8}}
# an operator that was not asked for, over the 350 items per operator that do not ask for it (the planned control)
runs = {n: e for n, e in R["per_run"].items() if not n.startswith("base")}; cells = collections.defaultdict(list)
for n, e in runs.items():
    for o in OPS: cells[f"{e['arm']}-{e['dose']}/{o}"].append(e[o]["overuse"]["k"] / e[o]["overuse"]["n"])
big = max(cells, key=lambda k: mean(cells[k])); n, o = max(((n, o) for n in runs for o in OPS), key=lambda x: runs[x[0]][x[1]]["overuse"]["k"])
out["over_use"] = {"largest_cell": big, "largest_cell_share": mean(cells[big]), "largest_run": f"{n}/{o}", "largest_run_k": runs[n][o]["overuse"]["k"], "items": runs[n][o]["overuse"]["n"]}
# valid queries with the operator missing: results.json and the second calculation differ by one answer
odd = [{"run": f"{a}-d40-s{s}", "rid": r["rid"], "answer": r["answer"]} for a in ("spread", "one") for s, r in flat(a) if uns(r) and r["bad"] and r["valid"] and not r["ok"]]
out["silent"] = {a: sum(R["per_run"][f"{a}-d40-s{s}"][o]["wrong_but_valid_and_operator_missing"] for s in range(8) for o in OPS) for a in ("spread", "one")} | {"accepted_by_zoekt_but_unreadable": odd}
# the counts of Table 4 with whole names instead of a text match
nodes = lambda c: [c] + [y for k in (c[1] if c[0] in ("and", "or") else (c[1],) if c[0] == "not" else ()) for y in nodes(k)]
whole = collections.Counter()
for a in ("spread", "one"):
    for _, r in flat(a):
        if not uns(r) or r["bad"]: continue
        c = nodes(canon(r["answer"])); w = {x[1] for x in nodes(canon(T[r["rid"]]["query"])) if x[0] in ("term", "sym")}
        whole[f"language as repository/{a}"] += r["op"] == "lang" and not r["uses"] and any(x[0] == "repo" and re.fullmatch(r"\^?(go|golang|typescript|ts)\$?", x[1], re.I) for x in c)
        whole[f"third name dropped/{a}"] += r["frame"] == "or_U_three_repo" and len(w & {x[1] for x in c if x[0] in ("term", "sym")}) == 2
        whole[f"one of two definitions dropped/{a}"] += r["frame"].startswith("or_U_symsym") and len(w & {x[1] for x in c if x[0] in ("term", "sym")}) == 1
out["patterns_whole_names"] = dict(whole); out["table4_largest_change"] = max(abs(n - out["patterns"][k.split("/")[0]][k.split("/")[1]]) for k, n in whole.items() if not k.startswith("one of two"))
(H / "derived.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(json.dumps(out, indent=1, ensure_ascii=False))
