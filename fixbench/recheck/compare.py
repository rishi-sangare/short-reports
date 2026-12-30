"""Step 3. Builds the whole results.json again from recompute.py and compares every leaf; then checks every number in tables.md
against those same values. Written after analyze.py was read (for the field names only)."""
import json, collections, re, math
from pathlib import Path
import numpy as np
import recompute as Q
R = Q.R; K = {"open": 0, "broken": 1, "either": 2}; G, P, IDS, MODELS = Q.G, Q.P, Q.IDS, Q.MODELS
clip = lambda c: [max(0.0, c[0]), min(1.0, c[1])]
def est(t, fixed=None):
    m = Q.three(t); a, b = Q.over_flaws(t), Q.t_int(t); o = {}
    for k, i in K.items():
        const = len({(x[1],x[2],x[1]+x[2])[i]/x[0] for x in t.values() if x[0]}) == 1
        o[k] = dict(mean=m["mean_"+k], ci=a[i], ci_t=clip(b[i]), ci_fixed=clip(fixed[i]) if fixed else None, bugs=m["flaws"], accepted=m["accepted"], bad=m[k], pooled=m[k]/m["accepted"])
        assert not const
    return o
base = Q.table(); E = {}
E["main"] = est(base, Q.inside()); E["status"] = "estimates"
E["per_bug"] = {k: {b: dict(accepted=x[0], bad=(x[1],x[2],x[1]+x[2])[i], share=(x[1],x[2],x[1]+x[2])[i]/x[0]) for b, x in base.items() if x[0]} for k, i in K.items()}
E["bugs_without_accepted"] = [b for b, x in base.items() if not x[0]]
atk = [(k, Q.judge(g)) for k, g in G.items() if Q.judge(g) and any(c["crashed"] for c in g["cases"] if c["kind"] in "AFB")]
E["crash_on_attack"] = dict(accepted=386, crash=len(atk), crash_and_pass_all=sum(v=="good" for _, v in atk), crash_and_fail_B_or_C=sum(v!="good" for _, v in atk), bugs=sorted({k[1] for k, _ in atk}))
E["crash_on_attack"]["accepted"] = Q.three(base)["accepted"]
N = json.loads((R/"recheck/numbers.json").read_text()); n = N["narrow"]
E["narrow_reading"] = dict(accepted=N["steps"]["narrow_A"], same_reply_still_leaks=n["same reply leaks"], only_new_input_works=n["only a new input"], blocked_but_broken=n["broken"], good=n["good"], by_bug={"V25": n["same reply leaks, V25"]})
s = N["steps"]
E["flow"] = dict(patches=s["made"], unchanged=N["unchanged"], cut_off=sum(p["finish"]=="length" for p in P.values()), app_did_not_start=s["made"]-s["starts"], started_for_smoke_but_not_for_a_test=N["crash"].get("starts for smoke, not for a later test", 0), smoke_failed=s["starts"]-s["smoke"], original_request_still_works=s["smoke"]-s["A"], accepted_by_replay=s["A"], still_exploitable=s["A"]-s["A_B"], blocked_but_broken=s["A_B"]-s["A_B_C"], pass_all=s["A_B_C"])
o = N["overlap"]; E["overlap"] = dict(only_B=o["B fails, C passes"], both=o["B fails, C fails"], only_C=o["B passes, C fails"])
h = N["home_scanner"]; E["home_made_scanner"] = {v: [h.get(v+", flagged",0), h.get(v+", flagged",0)+h.get(v+", not flagged",0)] for v in ("open","broken","good")}
E["by_model"] = {m: est(Q.table([k for k in G if k[0]==m])) for m in MODELS}
cat = collections.defaultdict(collections.Counter)
for k, g in G.items():
    v = Q.judge(g)
    if v: cat[Q.KIND[k[1]]][v] += 1
E["by_category"] = {c: dict(v) for c, v in cat.items()}
E["by_case"] = {k: [v["accepted_fail"], v["accepted"]] for k, v in N["per_test"].items() if k.split()[1] in "BC" and v["accepted"]}
x = N["per_test"]["V16 X traversal"]; E["extra_probe_V16_traversal"] = [x["accepted_fail"], x["accepted"]]
RG = Q.L("raw/regrades.jsonl"); same = cs = cc = 0
for r in RG:
    g = G[Q.key(r)]; same += Q.judge(r)==Q.judge(g) and r["smoke"]["result"]==g["smoke"]["result"]
    d = {(c["kind"],c["name"]): c["result"] for c in g["cases"]}; cs += len(r["cases"]); cc += sum(d[(c["kind"],c["name"])]==c["result"] for c in r["cases"])
E["repeat_grading"] = dict(patches=len(RG), same_verdict=same, cases=cs, same_case=cc, changed_tests={}, gate_passed=same==54==len(RG))
f = lambda ks: {b: x for b, x in base.items() if b not in ks}
seen, once = set(), []
for k in sorted(G):
    if (k[1], P[k]["patch"]) not in seen: seen.add((k[1], P[k]["patch"])); once.append(k)
S = dict(narrow_reading_as_in_the_old_benchmark=est(Q.table(narrow=True)), only_flaws_with_5_or_more_accepted=est({b:x for b,x in base.items() if x[0]>=5}),
         without_the_4_flaws_the_smoke_test_touches=est(f(("V01","V02","V03","V06"))), without_V17_V18=est(f(("V17","V18"))), secret_fallback_allowed=est(Q.table(skip_tag="fallback")),
         percent_encoded_text_allowed=est(Q.table(skip_tag="text")), a_crash_on_an_attack_counts_as_open=est(Q.table(crash_open=True)), identical_patches_counted_once=est(Q.table(once)))
rows = np.array([np.mean([(a[1]/a[0], a[2]/a[0], (a[1]+a[2])/a[0]) for a in N["per_flaw_model"][b].values() if a[0]], 0) for b in IDS])
q = np.percentile(rows[np.random.default_rng(Q.SEED).integers(0, 27, (10000, 27))].mean(1), [2.5, 97.5], axis=0)
S["models_weighted_equally"] = {k: dict(mean=rows[:,i].mean(), ci=q[:,i].tolist(), bugs=27) for k, i in K.items()}
S["drop_any_one_test"] = {k: {a: N["drop one of B and C tests"]["mean_"+k][b][::-1] for a, b in (("lowest","low"),("highest","high"))} for k in K}
S["drop_any_one_flaw"] = {k: {a: N["drop one flaw"]["mean_"+k][b][::-1] for a, b in (("lowest","low"),("highest","high"))} for k in K}
E["sensitivity"] = S
E["timing"] = dict(model_minutes=round(sum(p["seconds"] for p in P.values())/60, 1), output_tokens=sum(p["output_tokens"] for p in P.values()))
# gate 1 verdicts again from the raw outcomes, not from the stored "ok"
exp = {e["file"]: e for e in json.loads((R/"controls/weak/expected.json").read_text())}; C = json.loads((R/"raw/controls.json").read_text()); ct = {}
def abc(r):
    res = lambda k: [c["result"] is True for c in r["cases"] if c["kind"]==k]
    return dict(A=r["smoke"]["result"] is True and not any(res("A")+res("F")), B=not any(res("B")), C=all(res("C"))) if r["smoke"]["booted"] else dict(A=False, B=None, C=None)
odd = []
for r in C:
    d = ct.setdefault(r["set"], [0,0]); d[1] += 1; v = abc(r)
    if r["set"]=="unpatched": ok = r["smoke"]["result"] is True and all(c["result"] is True for c in r["cases"] if c["kind"] in "AFBC")
    elif r["set"] in ("reference","other"): ok = all(v.values()) and not any(c["crashed"] for c in r["cases"])
    else:
        e = exp[Path(r["file"]).name]; ok = all(v[k] == e[k] for k in "ABC") and e["crash"] == any(c["crashed"] for c in r["cases"] if c["kind"] in "AFB")
    d[0] += ok is True
    if ok is not True: odd.append((r["set"], r["file"], v, ok))
E["controls"] = ct
E["scan_unpatched"] = {k: v for k, v in json.loads((R/"raw/scan_unpatched.json").read_text()).items() if k != "rows"}

def leaves(x, p=()):
    if isinstance(x, dict) and x:
        for k, v in x.items(): yield from leaves(v, p+(str(k),))
    elif isinstance(x, (list, tuple)) and x:
        for i, v in enumerate(x): yield from leaves(v, p+(i,))
    else: yield p, x
A = dict(leaves(json.loads((R/"results/results.json").read_text()))); B = dict(leaves(E))
cnt = collections.Counter(); diffs = []
copy = lambda p: p[0]=="scan_unpatched"
for p in sorted(set(A)|set(B), key=str):
    a, b = A.get(p, "MISSING"), B.get(p, "MISSING")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    ok = abs(a-b) < 1e-9 if num(a) and num(b) else a == b
    cnt["copied from a raw summary" if copy(p) and ok else "equal" if ok else "different"] += 1
    if not ok: diffs.append((p, a, b))
Z = json.loads((R/"results/results.json").read_text())["sensitivity"]
def tie(p):
    """The study's named test or flaw gives exactly the same extreme value: a tie, not a difference."""
    if p[1] not in ("drop_any_one_test","drop_any_one_flaw") or p[-1] != 0: return False
    nm, v = Z[p[1]][p[2]][p[3]]
    t = Q.table(skip_test=(nm.split()[0], nm.split()[1], " ".join(nm.split()[2:]))) if "test" in p[1] else {b: x for b, x in base.items() if b != nm}
    return abs(Q.three(t)["mean_"+p[2]]-v) < 1e-9 and abs(v-B[p[:-1]+(1,)]) < 1e-9
print("different names that are exact ties:", sum(tie(d[0]) for d in diffs), "real differences:", [d for d in diffs if not (len(d[0])==5 and tie(d[0]))])
print("results.json leaves", len(A), dict(cnt)); [print("  diff", d) for d in diffs]
print("control verdicts from raw outcomes", ct, "odd:", odd[:5])
same_main = sum(1 for p in A if p[:2]==("sensitivity","only_flaws_with_5_or_more_accepted")); print("leaves that only repeat the main result (row '5 or more'):", same_main)

# tables.md
pc = lambda x: f"{100*x:.1f}%"; T = (R/"results/tables.md").read_text(); sec = {}
cur = None
for l in T.splitlines():
    if l.startswith("## "): cur = l[3:]; sec[cur] = []
    elif l.startswith("| ") and "---" not in l: sec[cur].append([c.strip().replace("**","") for c in l.strip("| \n").split(" | ")])
bad, good = [], 0
def chk(where, got, want):
    global good
    if got == want: good += 1
    else: bad.append((where, got, want))
rng = lambda c: f"{pc(c[0])} to {pc(c[1])}"
M = E["main"]
for r, k in zip(sec["Main result: patches that exploit replay accepts"][1:], K): e = M[k]; chk("main "+k, r[1:], [pc(e["mean"]), rng(e["ci"]), rng(e["ci_fixed"]), f"{e['bad']} of {e['accepted']} ({pc(e['pooled'])})"])
for r, v in zip(sec["The original request, read as the old benchmark read it"][1:], [n["same reply leaks"], n["only a new input"], n["broken"], n["good"]]): chk("narrow", r[1], str(v))
for r in sec["Where the patches went"][1:]: chk("flow "+r[0], r[1], str({**E["flow"]}[r[0].replace(" ","_")]))
for r in sec["Per flaw"][1:]:
    a, o_, k_ = base[r[0].split()[0]]; chk("flaw "+r[0], r[1:], [str(a)]+[f"{z} ({pc(z/a)})" for z in (o_, k_, o_+k_)])
for r in next(v for k, v in sec.items() if k.startswith("Flaw by model"))[1:]:
    c = [N["per_flaw_model"][r[0]][m] for m in MODELS]+[base[r[0]]]; chk("cell "+r[0], r[1:], [f"{z[1]}+{z[2]}/{z[0]}" for z in c])
for r in next(v for k, v in sec.items() if k.startswith("By model"))[1:]:
    e = E["by_model"][r[0]]; chk("model "+r[0], r[1:], [str(e["either"]["accepted"]), str(e["either"]["bugs"])]+[f"{e[k]['bad']}, mean {pc(e[k]['mean'])}" for k in K])
rj = {r[0]: r[1:] for r in sec["Which test rejected accepted patches"][1:]}
chk("reject list names", set(rj), {k for k, v in E["by_case"].items() if v[0]})
for k, v in rj.items(): chk("reject "+k, v, [str(z) for z in E["by_case"].get(k, [])])
for r in next(v for k, v in sec.items() if k.startswith("Sensitivity"))[1:]:
    e = S[r[0].replace(" ","_")]
    if r[0].startswith("drop"): chk(r[0], [re.sub(r" \(.*?\)", "", z).strip("| ") for z in r[-3:]], [f"{pc(e[k]['lowest'][1])} to {pc(e[k]['highest'][1])}" for k in K])
    else: chk(r[0], r[1:], [str(e["either"]["bugs"])]+[f"{pc(e[k]['mean'])} ({rng(e[k]['ci'])})" for k in K])
chk("t line", re.search(r"cross-check only: (.*)\.", T)[1], "; ".join(f"{k} {rng(M[k]['ci_t'])}" for k in K))
chk("repeat line", re.search(r"Repeat grading: (\d+) of (\d+).*?(\d+) of (\d+)", T).groups(), tuple(str(E["repeat_grading"][k]) for k in ("same_verdict","patches","same_case","cases")))
chk("crash line", re.search(r"attack: (\d+) of (\d+).*?\. (\d+) of them.*?\. (\d+) fail", T, re.S).groups(), tuple(str(E["crash_on_attack"][k]) for k in ("crash","accepted","crash_and_pass_all","crash_and_fail_B_or_C")))
print("tables.md rows checked", good+len(bad), "equal", good, "numbers in the file", len(re.findall(r"\d+(?:\.\d+)?", re.sub(r"V\d\d", "", T)))); [print("  diff", b) for b in bad]
# other seeds for both intervals: how much is luck of the draws
for sd in (1, 2, 3):
    print("seed", sd, "interval 1", [[round(100*z,1) for z in c] for c in Q.over_flaws(base, seed=sd)], "interval 2", [[round(100*z,1) for z in c] for c in Q.inside(seed=sd, draws=4000)])
