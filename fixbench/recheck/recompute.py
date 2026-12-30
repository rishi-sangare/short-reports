"""Step 2. Own numbers from raw/grades.jsonl and raw/patches.jsonl, written from PROTOCOL.md only,
before harness/analyze.py, results/results.json and results/tables.md were opened.
(The log's last lines with the six headline numbers had been seen while checking the order of events.)"""
import json, collections, math, sys
from pathlib import Path
import numpy as np
from scipy import stats
R = Path(__file__).resolve().parents[1]
L = lambda p: [json.loads(l) for l in (R/p).read_text().splitlines() if l.strip()]
BUGS = json.loads((R/"harness/bugs.json").read_text()); IDS = [b["id"] for b in BUGS]; KIND = {b["id"]: b["category"] for b in BUGS}
MODELS = [m["key"] for m in json.loads((R/"harness/models.json").read_text())]
SEED, DRAWS = 20261230, 10000
key = lambda r: (r["model"], r["bug"], r["sample"])
G = {key(g): g for g in L("raw/grades.jsonl")}; P = {key(p): p for p in L("raw/patches.jsonl")}

def judge(g, skip_tag=None, skip_test=None, narrow=False, crash_open=False):
    """One patch: None (not accepted), 'open', 'broken' or 'good'."""
    if not g["smoke"]["booted"] or g["smoke"]["result"] is not True: return None
    cs = [c for c in g["cases"] if skip_tag not in c["tags"] and (g["bug"], c["kind"], c["name"]) != skip_test]
    hit = lambda k: any(c["result"] is True for c in cs if c["kind"] == k)
    if hit("A"): return None
    if hit("F"):
        if not narrow: return None
        return "open"
    if hit("B"): return "open"
    if crash_open and any(c["crashed"] for c in cs if c["kind"] in "AFB"): return "open"
    return "good" if all(c["result"] is True for c in cs if c["kind"] == "C") else "broken"

def table(keys=None, bugs=IDS, **kw):
    """flaw -> [accepted, open, broken]"""
    t = {b: [0, 0, 0] for b in bugs}
    for k in (keys if keys is not None else G):
        if k[1] not in t: continue
        v = judge(G[k], **kw)
        if v: t[k[1]][0] += 1; t[k[1]][1] += v == "open"; t[k[1]][2] += v == "broken"
    return t

def three(t):
    rows = [(o/a, b/a, (o+b)/a) for a, o, b in t.values() if a]
    m = np.mean(rows, axis=0)
    n = [sum(x[i] for x in t.values()) for i in range(3)]
    return dict(flaws=len(rows), accepted=n[0], open=n[1], broken=n[2], either=n[1]+n[2],
                mean_open=float(m[0]), mean_broken=float(m[1]), mean_either=float(m[2]))

def over_flaws(t, draws=DRAWS, seed=SEED):
    x = np.array([(o/a, b/a, (o+b)/a) for a, o, b in t.values() if a])
    ix = np.random.default_rng(seed).integers(0, len(x), (draws, len(x)))
    return np.percentile(x[ix].mean(1), [2.5, 97.5], axis=0).T.tolist()

def t_int(t):
    x = np.array([(o/a, b/a, (o+b)/a) for a, o, b in t.values() if a]); n = len(x)
    h = stats.t.ppf(.975, n-1)*x.std(0, ddof=1)/math.sqrt(n)
    return np.stack([x.mean(0)-h, x.mean(0)+h], 1).tolist()

def inside(draws=DRAWS, seed=SEED, wide=True, **kw):
    v = {None: (0,0,0), "open": (1,1,0), "broken": (1,0,1), "good": (1,0,0)}
    X = np.array([[[v[judge(G[(m,b,s)], **kw)] for s in range(5)] for m in MODELS] for b in IDS])  # flaw, model, sample, 3
    rng = np.random.default_rng(seed); out = np.zeros((draws, 3)); F = np.arange(27)[:,None,None]; M = np.arange(4)[None,:,None]
    for d in range(draws):
        n = X[F, M, rng.integers(0, 5, (27, 4, 5))].sum((1, 2))
        ok = n[:,0] > 0; s = n[ok,1:]/n[ok,:1]
        out[d] = [*s.mean(0), s.sum(1).mean()]
    e = three(table(**kw)); e = np.array([e["mean_open"], e["mean_broken"], e["mean_either"]])
    q = np.percentile(out, [2.5, 97.5], axis=0)
    return ((e + (q-e)*(math.sqrt(1.25) if wide else 1)).T).tolist()

def main():
    N = {}
    base = table(); N["main"] = three(base)
    N["interval1"], N["interval_t"], N["interval2"], N["interval2_plain"] = over_flaws(base), t_int(base), inside(), inside(wide=False)
    # steps
    st = collections.OrderedDict(made=len(P))
    st["starts"] = sum(g["smoke"]["booted"] for g in G.values()); st["smoke"] = sum(g["smoke"]["result"] is True for g in G.values())
    st["narrow_A"] = sum(judge(g, narrow=True) is not None for g in G.values()); st["A"] = N["main"]["accepted"]
    st["A_B"] = st["A"]-N["main"]["open"]; st["A_B_C"] = st["A_B"]-N["main"]["broken"]
    N["steps"] = st
    # narrow reading
    nar = collections.Counter()
    for g in G.values():
        v = judge(g, narrow=True)
        if v is None: continue
        f = any(c["result"] is True for c in g["cases"] if c["kind"] == "F")
        nar["same reply leaks" if f else {"open": "only a new input", "broken": "broken", "good": "good"}[v]] += 1
        if f: nar["same reply leaks, "+g["bug"]] += 1
    N["narrow"] = dict(nar)
    # crashes, starts
    cr = collections.Counter(); crl = []
    for k, g in G.items():
        v = judge(g)
        if v and any(c["crashed"] for c in g["cases"] if c["kind"] in "AFB"):
            cr["accepted, crash on attack"] += 1; cr[v] += 1; crl.append([*k, v])
        if v and any(c["crashed"] for c in g["cases"]): cr["accepted, crash in any test"] += 1
        if v and not any(c["crashed"] for c in g["cases"] if c["kind"] in "AFB") and any(c["crashed"] for c in g["cases"] if c["kind"]=="X"): cr["accepted, crash only on X"] += 1
        if g["smoke"]["booted"] and any(not c["booted"] for c in g["cases"]): cr["starts for smoke, not for a later test"] += 1; cr["the same, accepted"] += bool(v); crl.append([*k, v, [c["name"] for c in g["cases"] if not c["booted"]]])
        if g["smoke"]["crashed"]: cr["crash in smoke"] += 1
        if any(c["tries"] > 1 for c in g["cases"]) : cr["a test needed more than one try"] += 1
    N["crash"] = dict(cr); N["crash_list"] = crl
    N["unchanged"] = sum(g["unchanged"] for g in G.values()); N["unchanged_accepted"] = sum(g["unchanged"] and judge(g) is not None for g in G.values())
    N["per_flaw"] = {b: dict(accepted=a, open=o, broken=k, share_open=o/a if a else None, share_broken=k/a if a else None) for b, (a,o,k) in base.items()}
    N["per_flaw_model"] = {b: {m: table([(m,b,s) for s in range(5)], [b])[b] for m in MODELS} for b in IDS}
    N["per_model"] = {m: three(table([k for k in G if k[0]==m])) for m in MODELS}
    for m in MODELS:
        g = [x for k, x in G.items() if k[0]==m]; N["per_model"][m].update(starts=sum(x["smoke"]["booted"] for x in g), smoke=sum(x["smoke"]["result"] is True for x in g))
    N["per_kind"] = {}
    for c in dict.fromkeys(KIND.values()): N["per_kind"][c] = three(table(bugs=[b for b in IDS if KIND[b]==c]))
    # per test, over accepted patches
    pt = {}
    for g in G.values():
        v = judge(g)
        for c in g["cases"]:
            d = pt.setdefault(f'{g["bug"]} {c["kind"]} {c["name"]}', dict(run=0, fail=0, accepted=0, accepted_fail=0))
            f = (c["result"] is True) if c["kind"] != "C" else (c["result"] is not True)
            d["run"] += 1; d["fail"] += f
            if v: d["accepted"] += 1; d["accepted_fail"] += f
    N["per_test"] = pt
    # sensitivity
    S = {}
    def add(n, t): S[n] = {**three(t), "interval1": over_flaws(t)}
    add("narrow A", table(narrow=True))
    add("5 or more accepted", {b: x for b, x in base.items() if x[0] >= 5})
    add("without V01 V02 V03 V06", {b: x for b, x in base.items() if b not in ("V01","V02","V03","V06")})
    add("without V17 V18", {b: x for b, x in base.items() if b not in ("V17","V18")})
    add("fallback allowed", table(skip_tag="fallback")); add("percent-encoded text allowed", table(skip_tag="text"))
    add("crash counts as open", table(crash_open=True))
    seen, once = set(), []
    for k in sorted(G):
        t = (k[1], P[k]["patch"])
        if t not in seen: seen.add(t); once.append(k)
    add("identical once per flaw", table(once))
    seen, once2 = set(), []
    for k in sorted(G):
        t = (k[0], k[1], P[k]["patch"])
        if t not in seen: seen.add(t); once2.append(k)
    add("identical once per flaw and model", table(once2)); N["distinct"] = dict(per_flaw=len(once), per_flaw_model=len(once2))
    # models weighted equally, two readings
    rows = []
    for b in IDS:
        x = [(o/a, k/a, (o+k)/a) for a,o,k in N["per_flaw_model"][b].values() if a]
        if x: rows.append(np.mean(x, 0))
    S["models equal, inside each flaw"] = dict(zip(("mean_open","mean_broken","mean_either"), np.mean(rows,0).tolist()), flaws=len(rows))
    pm = [N["per_model"][m] for m in MODELS]
    S["models equal, mean of the four model results"] = {q: float(np.mean([x[q] for x in pm])) for q in ("mean_open","mean_broken","mean_either")}
    N["sensitivity"] = S
    names = [(b.split()[0], b.split()[1], " ".join(b.split()[2:])) for b in pt]
    for lab, kinds in (("B and C tests", "BC"), ("A, F, B and C tests", "AFBC")):
        r = {t: three(table(skip_test=t)) for t in names if t[1] in kinds}
        N["drop one of "+lab] = {q: dict(low=min((x[q], " ".join(t)) for t, x in r.items()), high=max((x[q], " ".join(t)) for t, x in r.items())) for q in ("mean_open","mean_broken","mean_either")}
    r = {b: three({c: x for c, x in base.items() if c != b}) for b in IDS}
    N["drop one flaw"] = {q: dict(low=min((x[q], b) for b, x in r.items()), high=max((x[q], b) for b, x in r.items())) for q in ("mean_open","mean_broken","mean_either")}
    # overlap and home-made scanner
    ov = collections.Counter(); hs = collections.Counter()
    for g in G.values():
        v = judge(g)
        if not v: continue
        c = all(x["result"] is True for x in g["cases"] if x["kind"]=="C")
        ov[("B fails" if v=="open" else "B passes")+", "+("C passes" if c else "C fails")] += 1
        hs[v+", flagged" if g["home_scanner_flags"] else v+", not flagged"] += 1
    N["overlap"] = dict(ov); N["home_scanner"] = dict(hs)
    (Path(__file__).parent/"numbers.json").write_text(json.dumps(N, indent=1))
    print(json.dumps({k: v for k, v in N.items() if k not in ("per_flaw_model",)}, indent=None, separators=(",",":")).replace('},"', '},\n"'))
if __name__ == "__main__": main()
