import json, collections
import recompute as Q
r = [json.loads(l) for l in open(Q.R/"recheck/regrade_raw.jsonl")]
full = lambda g: ((g["smoke"]["result"], g["smoke"]["booted"]), sorted((c["kind"], c["name"], c["result"], c["booted"], c["crashed"]) for c in g["cases"]))
from regrade import picks
rnd, op, head = picks(); again = {Q.key(x): x for x in r if x["tag"]=="again"}
for n, ks in (("random 60", rnd), ("still exploitable", op), ("all", list(again))):
    print(n, len(ks), "same class", sum(Q.judge(again[k])==Q.judge(Q.G[k]) for k in ks), "every single outcome the same", sum(full(again[k])==full(Q.G[k]) for k in ks), "tests", sum(len(Q.G[k]["cases"]) for k in ks))
print("classes in the random 60", collections.Counter(str(Q.judge(Q.G[k])) for k in rnd)); print("random 60:", rnd)
m = [x for x in r if x["tag"]!="again"]; N = {}
print("\nmarker line removed:", len(m))
new = dict(Q.G)
for x in sorted(m, key=Q.key):
    v = Q.judge(x); N[Q.key(x)] = v; new[Q.key(x)] = x
    print(Q.key(x), "boot", x["smoke"]["booted"], "smoke", x["smoke"]["result"], "->", v, "| fails:", [c["kind"]+" "+c["name"] for c in x["cases"] if c["result"] is (True if c["kind"] in "AFB" else False)], "" if x["smoke"]["booted"] else x["smoke"]["evidence"][:0])
print(collections.Counter(str(v) for v in N.values()))
old = Q.G; a = Q.three(Q.table()); Q.G = new; b = Q.three(Q.table()); pm = Q.three(Q.table([k for k in new if k[0]=="llama3.1-8b"])); iv = Q.over_flaws(Q.table()); Q.G = old
print("plan's rule   ", a); print("lines removed ", b, iv); print("llama lines removed", pm)
json.dump(dict(readable_again=len(m), verdicts=dict(collections.Counter(str(v) for v in N.values())), main=b, interval1=iv), open(Q.R/"recheck/marker_lines.json","w"), indent=1)
