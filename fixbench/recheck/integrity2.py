"""Step 1b, second agent. What integrity.py left open: the sleep, the sampling defaults, the model files, the 54 repeats and the reading lists."""
import json, csv, random, collections, datetime as D, inspect, glob, os
import recompute as Q
P = Q.L("raw/patches.jsonl"); G = Q.L("raw/grades.jsonl"); RG = Q.L("raw/regrades.jsonl")
T = lambda p: D.datetime.strptime(p["at"], "%Y-%m-%dT%H:%M:%S%z")
raw = (Q.R/"raw/patches.jsonl").read_bytes(); print("raw file: lines", raw.count(b"\n"), "ends with a line end:", raw.endswith(b"\n"), "lines that do not parse:", raw.count(b"\n")-len(P))
print("gaps of 60 s or more between two finished patches (gap minus the time the later patch says it took):")
for a, b in zip(P, P[1:]):
    g = (T(b)-T(a)).total_seconds()
    if g >= 60 or b["seconds"] >= 60: print("  ", Q.key(a), a["at"][11:19], "->", Q.key(b), b["at"][11:19], "gap", g, "own seconds", b["seconds"], "tokens", b["output_tokens"], b["finish"])
print("patches made in each model block, in order of the plan (sample, then flaw):", all([Q.key(p) for p in P][i*135:(i+1)*135] == [(m, b, s) for s in range(5) for b in Q.IDS] for i, m in enumerate(Q.MODELS)))
import mlx_lm.sample_utils as S
print("make_sampler defaults:", inspect.signature(S.make_sampler))
for m in json.loads((Q.R/"harness/models.json").read_text()):
    d = glob.glob(os.path.expanduser(f"~/.cache/huggingface/hub/models--{m['repo'].replace('/','--')}/snapshots/*")); print(m["key"], "snapshot folders:", [os.path.basename(x)[:12] for x in d], "wanted", m["revision"][:12])
keys = sorted(Q.G)
print("repeats are the planned random 54:", {Q.key(r) for r in RG} == set(random.Random(20261231).sample(keys, 54)))
R = list(csv.DictReader(open(Q.R/"results/reading/labels.csv"))); K = lambda r: (r["model"], r["bug"], int(r["sample"]))
bad = {k for k, g in Q.G.items() if Q.judge(g) in ("open", "broken")}; good = {k for k, g in Q.G.items() if Q.judge(g) == "good"}
fa, pa = {K(r) for r in R if r["sheet"] == "false_accepts"}, {K(r) for r in R if r["sheet"] != "false_accepts"}
print("reader's first list is exactly the 155:", fa == bad, len(fa), "| second list all pass everything:", pa <= good, len(pa))
old = [json.loads(l) for l in open(Q.R/"recheck/regrade_raw.jsonl")]
a92 = {Q.key(r) for r in old if r["tag"] == "again"}; g4 = {Q.key(r) for r in RG}
print("distinct patches graded more than once: gate 4", len(g4), "| recheck", len(a92), "| both together", len(a92 | g4), "| of the 386 accepted", len({k for k in a92 | g4 if Q.judge(Q.G[k])}))
# counts the plan states, and flags that recompute.py took from the raw file
k = collections.Counter(); per = collections.defaultdict(collections.Counter)
cases = {(g["bug"], c["kind"], c["name"]) for g in G for c in g["cases"]}
for b, kind, n in cases: k[kind] += 1; per[kind][b] += 1
print("tests per kind", dict(k), "| per flaw, lowest and highest:", {x: (min(v.values()), max(v.values())) for x, v in per.items()}, "| flaws with F:", sorted(per["F"]))
src = {b["id"]: (Q.R/"target"/b["file"]).read_text().strip() for b in Q.BUGS}
print("'unchanged' flag agrees with the text:", all(g["unchanged"] == (Q.P[Q.key(g)]["patch"].strip() == src[g["bug"]]) for g in G))
W = json.loads((Q.R/"raw/scan_unpatched.json").read_text()); print("gate 2 rows:", len(W["rows"]), "example", W["rows"][0])
A = json.loads((Q.R/"results/results.json").read_text())
def leaves(x):
    if isinstance(x, dict): yield from (l for v in x.values() for l in leaves(v))
    elif isinstance(x, list) and x: yield from (l for v in x for l in leaves(v))
    else: yield x
L = list(leaves(A)); S = A["sensitivity"]
print("leaves in results.json", len(L), "| empty (no value):", sum(v is None or v == [] or v == {} for v in L), "| row '5 or more' that only repeats the main result:", len(list(leaves(S["only_flaws_with_5_or_more_accepted"]))))
print("did not start, by model", dict(collections.Counter(g["model"] for g in G if not g["smoke"]["booted"])))
print("accepted by each model per flaw, cells with 0 accepted:", sum(not any(Q.judge(Q.G[(m, b, s)]) for s in range(5)) for m in Q.MODELS for b in Q.IDS), "of 108")
