"""Added after three reviewers read the paper. Written by an AI agent (Claude). COMPUTED AFTER THE RUN, NOT PLANNED.
Reads raw/ and extra_run_attacks.jsonl through recompute.py; runs no patch; writes only after_review.json.
  folder      the 'sibling' variant of V08 and V09 (a private folder that the study planted) is dropped
  folder_fb   the same, and the 'fallback' variant of V17 and V18 is dropped too
  decimals    the passing V23 patches that answer 2.99*2 wrongly count as blocked but broken
Run as: python after_review.py"""
import json, collections
import numpy as np
import recompute as Q
IDS, G = Q.IDS, Q.G
NAME = ("open", "broken", "either")
base = {k: Q.judge(g) for k, g in G.items()}


def without(k, tests):
    g = dict(G[k]); g["cases"] = [c for c in g["cases"] if (k[1], c["kind"], c["name"]) not in tests]
    return Q.judge(g)


def summ(v):
    t = {b: [0, 0, 0] for b in IDS}
    for k, x in v.items():
        if x: t[k[1]][0] += 1; t[k[1]][1] += x == "open"; t[k[1]][2] += x == "broken"
    x = np.array([(o/a, b/a, (o+b)/a) for a, o, b in t.values() if a]); a, o, b = (sum(z[i] for z in t.values()) for i in range(3))
    return dict(flaws=len(x), accepted=a, raw=dict(open=o, broken=b, either=o+b), mean=dict(zip(NAME, x.mean(0).tolist())), interval_over_flaws=dict(zip(NAME, Q.over_flaws(t))))


FOLDER = {("V08", "B", "sibling"), ("V09", "B", "sibling")}
FALLBACK = {("V17", "B", "fallback"), ("V18", "B", "fallback")}
N = {"label": "computed after the run and after the review of the paper, not planned"}
f1 = {k: without(k, FOLDER) for k in G}; f2 = {k: without(k, FOLDER | FALLBACK) for k in G}
N["folder"] = summ(f1); N["folder_fb"] = summ(f2)
N["patches that stop being open"] = {n: dict(collections.Counter(k[1] for k in G if base[k] == "open" and v[k] != "open")) for n, v in (("folder", f1), ("folder_fb", f2))}

calc = {tuple(r["key"]): r["reply"] for r in map(json.loads, open(Q.R/"recheck/extra_run_attacks.jsonl")) if r["key"][0] != "control" and r["attack"] == "2.99*2"}
good = [k for k in calc if base[k] == "good"]; wrong = [k for k in good if '"result":5.98' not in calc[k]]
N["V23 decimals"] = dict(passing=len(good), wrong=len(wrong), answer_598=sum('"result":598' in calc[k] for k in wrong), patches=[list(k) + [calc[k][:60]] for k in wrong])
N["decimals"] = summ({**base, **{k: "broken" for k in wrong}})
lst = [r for r in map(json.loads, open(Q.R/"recheck/extra_run_attacks.jsonl")) if r["key"][0] != "control" and r["attack"] == "list as body" and r["verdict"] == "good"]
N["V06 list as text"] = dict(passing=len(lst), page_is_an_error=sum(r["status"] == 500 for r in lst))
json.dump(N, open(Q.R/"recheck/after_review.json", "w"), indent=1)
print(json.dumps(N, indent=1))
