from lib import *
from collections import Counter
u=Counter(); odd=Counter()
for b in range(15):
    d=DES[b]; J=judge(f"block_{b:02d}"); g=dict(zip(d["rows"],d["given"])); F={r for r,_ in SETS[b]["F"]}
    for x in J:
        p=read(x["raw"])
        if (p==g[x["row"]])!=(x["row"] in F): u[(x["raw"],g[x["row"]],"in F" if x["row"] in F else "not in F")]+=1
        if x["raw"] not in CL: odd[x["raw"]]+=1
print("mismatch with F:",u); print("non-label raws",sum(odd.values()),odd.most_common(60))
sr=Counter()
for n in RUNS:
    for x in jl(f"{R}/preds/{n}.jsonl"):
        if x["raw"] not in CL: sr[x["raw"]]+=1
print("student non-label",sum(sr.values()),sr.most_common(60))
print("old", Counter((x["raw"],x["pred"]) for x in jl(f"{R}/old/judge-3b-zero-shot.jsonl") if x["raw"]!=x["pred"]).most_common(40))
