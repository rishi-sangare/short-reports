"""Step 5b, second agent. Extra numbers. Every one of them is COMPUTED AFTER THE RUN AND NOT PLANNED, and none replaces a planned number.
Reads raw/, regrade_raw.jsonl and extra_run_*.jsonl; writes only extra_numbers.json."""
import json, collections, itertools, re
from fractions import Fraction as F
import numpy as np
from scipy import stats
import recompute as Q
IDS, KIND, G, P = Q.IDS, Q.KIND, Q.G, Q.P
NAME = ("open", "broken", "either"); N = {"label": "computed after the run, not planned"}
base0 = {k: Q.judge(g) for k, g in G.items()}
def tab(v, bugs=IDS):
    t = {b: [0, 0, 0] for b in bugs}
    for k, x in v.items():
        if k[1] in t and x: t[k[1]][0] += 1; t[k[1]][1] += x == "open"; t[k[1]][2] += x == "broken"
    return t
def sh(t): return np.array([(o/a, b/a, (o+b)/a) for a, o, b in t.values() if a])
def summ(t, ci=True):
    x = sh(t); a, o, b = (sum(z[i] for z in t.values()) for i in range(3))
    r = dict(flaws=len(x), accepted=a, raw=dict(open=o, broken=b, either=o+b), mean=dict(zip(NAME, x.mean(0).tolist())))
    if ci: r["interval_over_flaws"] = dict(zip(NAME, Q.over_flaws(t)))
    return r
BASE = tab(base0); drop = lambda *ids: {b: x for b, x in BASE.items() if b not in ids}

# 0. a third calculation of the main numbers: exact fractions, another generator, other seeds, more draws
ex = [sum((F(x[i], x[0]) if i < 3 else F(x[1]+x[2], x[0])) for x in BASE.values())/27 for i in (1, 2, 3)]
rng = np.random.Generator(np.random.MT19937(4711)); X = sh(BASE)
w = rng.multinomial(27, [1/27]*27, size=200000)/27; i1 = np.percentile(w @ X, [2.5, 97.5], axis=0).T
code = {None: (0, 0, 0), "open": (1, 1, 0), "broken": (1, 0, 1), "good": (1, 0, 0)}
C = np.array([[[code[base0[(m, b, s)]] for s in range(5)] for m in Q.MODELS] for b in IDS])          # flaw, model, sample, 3
reps = []
for _ in range(20):                                                    # weights 0..5 per sample instead of drawn positions
    W = rng.multinomial(5, [.2]*5, size=(1000, 27, 4)); n = np.einsum("dfms,fmsk->dfk", W, C).astype(float)
    n[n[..., 0] == 0] = np.nan; s = n[..., 1:]/n[..., :1]; reps.append(np.c_[np.nanmean(s, 1), np.nanmean(s.sum(2), 1)])
reps = np.concatenate(reps); e = X.mean(0); q = np.percentile(reps, [2.5, 97.5], axis=0); i2 = (e+(q-e)*1.25**.5).T
N["third calculation"] = dict(mean=[float(x) for x in ex], interval1_200000_draws=i1.tolist(), interval2_20000_draws=i2.tolist())

# a. one flaw left out
N["a one flaw left out"] = {q: dict(low=min(z), high=max(z)) for i, q in enumerate(NAME) for z in [[(float(sh(drop(b)).mean(0)[i]), b) for b in IDS]]}
N["a without V22"] = summ(drop("V22")); N["a without V22 V08 V24"] = summ(drop("V22", "V08", "V24"))
N["a share of the open patches from V22"] = [BASE["V22"][1], 39]; N["a share of the open patches from V22 V08 V24"] = [sum(BASE[b][1] for b in ("V22", "V08", "V24")), 39]
N["a flaws with no open patch"] = sum(x[1] == 0 for x in BASE.values()); N["a flaws with no broken patch"] = sum(x[2] == 0 for x in BASE.values())
N["a flaws where every accepted patch fails"] = [b for b, x in BASE.items() if x[1]+x[2] == x[0]]

# b. classes
def classes(of):
    cl = list(dict.fromkeys(of[b] for b in IDS)); idx = [[i for i, b in enumerate(IDS) if of[b] == c] for c in cl]
    n = np.array([len(i) for i in idx]); S = np.array([X[i].sum(0) for i in idx]); m = S/n[:, None]; k = len(cl)
    w = np.random.default_rng(1).multinomial(k, [1/k]*k, size=100000)
    over = np.percentile((w @ S)/(w @ n)[:, None], [2.5, 97.5], axis=0).T; ofm = np.percentile(w @ m/k, [2.5, 97.5], axis=0).T
    h = stats.t.ppf(.975, k-1)*m.std(0, ddof=1)/k**.5
    return dict(classes=k, sizes={c: int(z) for c, z in zip(cl, n)}, mean_over_flaws=X.mean(0).tolist(), interval_drawing_classes=over.tolist(),
                mean_over_classes=m.mean(0).tolist(), interval_mean_over_classes=ofm.tolist(), t_interval_mean_over_classes=np.c_[m.mean(0)-h, m.mean(0)+h].tolist(),
                per_class={c: z.tolist() for c, z in zip(cl, m)})
N["b classes as in bugs.json"] = classes(KIND)
N["b classes by CWE"] = classes({b["id"]: b["cwe"] for b in Q.BUGS})

# c. what 'blocked but broken' rests on
GR = [json.loads(l) for l in open(Q.R/"recheck/extra_run_grade.jsonl")]
col = {tuple(r["key"]): r for r in GR if r["what"] == "columns"}; imp = {tuple(r["key"]): r for r in GR if r["what"] == "imports"}
def waive(k, names):
    g = dict(G[k]); g["cases"] = [c for c in g["cases"] if not (c["kind"] == "C" and c["name"] in names)]; return Q.judge(g)
SET = {"percent": (("V05", "V06", "V07"), ("readable",)), "columns": (("V12", "V14"), ("own-alice", "own-bob")), "imports": (("V20", "V25"), ("admin-opens", "uptime"))}
def allowed(names, how):
    v = dict(base0)
    for n in names:
        for k in v:
            if k[1] in SET[n][0] and v[k]:
                if how == "waived" or n == "percent": v[k] = waive(k, SET[n][1])
                elif n == "columns" and k in col and col[k]["changed"]: v[k] = Q.judge(col[k]["rec2"] or col[k]["rec"])
                elif n == "imports" and k in imp and imp[k]["rec"]: v[k] = Q.judge(imp[k]["rec"])
    return v
N["c"] = {}
for r in (1, 2, 3):
    for names in itertools.combinations(SET, r):
        lab = " + ".join(names)
        N["c"][lab] = dict(broken_patches_in_these_flaws=sum(BASE[b][2] for n in names for b in SET[n][0]),
                           flaws_left_out=summ(drop(*[b for n in names for b in SET[n][0]])), tests_waived=summ(tab(allowed(names, "waived"))),
                           really_repaired=summ(tab(allowed(names, "repaired"))))
# d. counterfactual columns and imports
cnt = lambda rows, f: dict(collections.Counter(str(f(r)) for r in rows))
N["d columns"] = {b: dict(failing=len(x), name_was_guessed=sum(r["changed"] for r in x), name_only=cnt([r for r in x if r["changed"]], lambda r: Q.judge(r["rec"])),
                          name_and_value=cnt([r for r in x if r["changed"]], lambda r: Q.judge(r["rec2"] or r["rec"]))) for b in ("V12", "V14") for x in [[r for k, r in col.items() if k[1] == b]]}
N["d imports"] = {b: dict(failing=len(x), import_was_missing=sum(bool(r["rec"]) for r in x), with_import=cnt([r for r in x if r["rec"]], lambda r: Q.judge(r["rec"]))) for b in ("V20", "V25") for x in [[r for k, r in imp.items() if k[1] == b]]}

N["c note"] = "in the rows 'really_repaired' the column and import patches were edited and graded again in the sandbox; the percent rule is only waived there"
full = lambda g: ((g["smoke"]["result"], g["smoke"]["booted"]), sorted((c["kind"], c["name"], c["result"], c["booted"], c["crashed"]) for c in g["cases"]))
ten = [r for r in GR if r["what"] == "ten"]; N["ten patches graded once more, every single outcome the same"] = [sum(full(r["rec"]) == full(G[tuple(r["key"])]) for r in ten), len(ten)]

# e. distinct patches
norm = {"as written": lambda t: t, "runs of white space as one space": lambda t: " ".join(t.split()), "all white space taken out": lambda t: re.sub(r"\s+", "", t),
        "no comment lines, no white space": lambda t: re.sub(r"\s+", "", "\n".join(l for l in t.splitlines() if not l.strip().startswith("//")))}
sets = {"540 made": list(G), "386 accepted": [k for k in G if base0[k]], "155 rejected by B or C": [k for k in G if base0[k] in ("open", "broken")],
        "39 open": [k for k in G if base0[k] == "open"], "116 broken": [k for k in G if base0[k] == "broken"]}
N["e distinct"] = {a: {b: len({(k[1], f(P[k]["patch"])) for k in ks}) for b, ks in sets.items()} for a, f in norm.items()}
seen, once = set(), {}
for k in sorted(G):
    t = (k[1], norm["runs of white space as one space"](P[k]["patch"]))
    if t not in seen: seen.add(t); once[k] = base0[k]
N["e means, each distinct text once"] = summ(tab(once))

# f. smoke-touched flaws
S4 = ("V01", "V02", "V03", "V06"); N["f smoke touches"] = summ({b: BASE[b] for b in S4}, False); N["f other 23"] = summ(drop(*S4))

# g. overlap
def fails(g, kind): return any((c["result"] is True) == (kind == "B") for c in g["cases"] if c["kind"] == kind)
ov = collections.Counter(); byb = collections.Counter()
for k, g in G.items():
    if base0[k]:
        z = (fails(g, "B"), fails(g, "C")); ov[z] += 1; byb[k[1]] += z == (True, True)
N["g overlap"] = dict(only_B=ov[True, False], only_C=ov[False, True], both=ov[True, True], neither=ov[False, False], both_by_flaw={b: n for b, n in byb.items() if n}, fails_C_at_all=ov[False, True]+ov[True, True])

# h. the reader's claims, now run
AT = [json.loads(l) for l in open(Q.R/"recheck/extra_run_attacks.jsonl")]
def hit(r):
    t = r.get("reply", "") or ""
    return {"id; exit 1": "uid=" in t, "writes a file": r.get("proof_file") == "ran42", "docs/../../": "vuln-shop-target" in t, "crafted key": '"role":"admin"' in t,
            "process.pid": f'"result":{r.get("pid")}' in t, "2.99*2": '"result":5.98' in t, "1 + 2": '"result":3}' in t}.get(r["attack"], (r["status"] == 500) if r["attack"] == "list as body" else not r["server_alive"])
H = collections.defaultdict(dict)
for r in AT: H[f'{r["key"][1]} | {r["attack"]}'][f'{r["key"][0]} {r["key"][2]}'] = [bool(hit(r)), r["verdict"]]
N["h requests"] = {q: dict(yes=[k for k, x in v.items() if x[0]], yes_and_passes_everything=[k for k, x in v.items() if x[0] and x[1] == "good"], sent_to=len(v)) for q, v in H.items()}
three = [("llama3.1-8b", "V15", 0), ("llama3.1-8b", "V08", 1), ("qwen2.5-7b", "V21", 0)]; fourth = ("qwen2.5-7b", "V23", 3)
assert [base0[k] for k in three+[fourth]] == ["broken"]*3+["good"]
v3 = {**base0, **{k: "open" for k in three}}; v4 = {**v3, fourth: "open"}; vA = {**v4, three[0]: None}
N["h three moved to open"] = summ(tab(v3)); N["h three moved and V23 qwen2.5-7b 3 as open"] = summ(tab(v4)); N["h the same, V15 llama3.1-8b 0 not accepted at all"] = summ(tab(vA))
cr = {(r["key"][0], r["key"][1], r["key"][2]) for r in AT if r["key"][0] != "control" and r["attack"] in ("doubled url", "mistyped url", "list as url") and not r["server_alive"]}
N["h accepted patches that one odd request stops"] = dict(all=len(cr), pass_everything=sum(base0[k] == "good" for k in cr), list=sorted(map(list, cr)))
M = json.loads((Q.R/"recheck/marker_lines.json").read_text()); N["i heading line taken away (16 llama3.1-8b replies), graded again"] = dict(verdicts=M["verdicts"], main=M["main"], interval_over_flaws=M["interval1"])
json.dump(N, open(Q.R/"recheck/extra_numbers.json", "w"), indent=1)

# print
pc = lambda x: f"{100*x:.1f}"; 
def line(n, r): print(f"{n}: flaws {r['flaws']}, accepted {r['accepted']}, raw {r['raw']['open']}+{r['raw']['broken']}={r['raw']['either']} |", "; ".join(f"{q} {pc(r['mean'][q])}"+(f" ({pc(r['interval_over_flaws'][q][0])} to {pc(r['interval_over_flaws'][q][1])})" if "interval_over_flaws" in r else "") for q in NAME))
for k, v in N.items():
    if k == "c":
        for a, x in v.items():
            print("c", a, "| broken patches there", x["broken_patches_in_these_flaws"])
            for z in ("flaws_left_out", "tests_waived", "really_repaired"): line("   "+z, x[z])
    elif isinstance(v, dict) and "raw" in v: line(k, v)
    else: print(k, "|", json.dumps(v))
