from lib import *
from datetime import datetime
from collections import Counter
bad=0
def ck(n,ok,i=""):
    global bad; bad+=not ok; print("ok  " if ok else "FAIL",n,i)
have=sorted(f[:-5] for f in os.listdir(f"{R}/runs") if f.endswith(".json"))
ck("exactly the 50 planned runs",have==sorted(RUNS) and sorted(f[:-6] for f in os.listdir(f"{R}/preds"))==sorted(RUNS) and sorted(os.listdir(f"{R}/adapters"))==sorted(RUNS),len(have))
M={n:js(f"{R}/runs/{n}.json") for n in RUNS}; A={n:js(f"{R}/adapters/{n}/adapter_config.json") for n in RUNS}
ck("names",all(M[n]["name"]==n for n in RUNS))
ck("seed 100+block",all(M[n]["seed"]==100+int(n[1:3])==A[n]["seed"] for n in RUNS))
ck("n_train = set size",all(M[n]["n_train"]==len(SETS[int(n[1:3])][n[4]]) for n in RUNS))
strip=lambda a:json.dumps({k:v for k,v in a.items() if k not in("seed","data","adapter_path")},sort_keys=True)
ck("training settings identical",len({strip(A[n]) for n in RUNS})==1)
ck("data and adapter paths name the right run",all(A[n]["data"].endswith("text/"+n) and A[n]["adapter_path"].endswith("adapters/"+n) for n in RUNS))
ck("env/code/plan identical",len({json.dumps(M[n]["env"],sort_keys=True) for n in RUNS})==1)
g=js(f"{R}/gates/gates.json"); ck("env same as gates",g["env"]==M[RUNS[0]]["env"])
e=M[RUNS[0]]["env"]
for f,h in e["code_sha"].items(): ck("current file = recorded hash "+f,fsha(f"{R}/{f}")==h)
ck("PROTOCOL.md = recorded hash",fsha(f"{R}/PROTOCOL.md")==e["protocol_sha"])
ck("judge metas same env, batched",all((lambda m:m["env"]==e and m["batched"])(js(p)) for p in glob.glob(f"{R}/judge/*/part_*.meta.json")),len(glob.glob(f"{R}/judge/*/part_*.meta.json")))
ck("adapter hashes",all(fsha(f"{R}/adapters/{n}/adapters.safetensors")==M[n]["adapter_sha"] for n in RUNS))
ck("50 distinct adapters",len({M[n]["adapter_sha"] for n in RUNS})==50)
ck("loss log 10 points to 500, finite",all([x["iteration"] for x in M[n]["loss"]]==list(range(50,501,50)) and all(x["train_loss"]==x["train_loss"]<100 for x in M[n]["loss"]) for n in RUNS))
ck("preds rows = test rows in order",all([x["row"] for x in jl(f"{R}/preds/{n}.jsonl")]==TEST["rows"] for n in RUNS))
ck("preds files all different",len({fsha(f"{R}/preds/{n}.jsonl") for n in RUNS})==50)
jt=judge("test"); ck("judge test rows",[x["row"] for x in jt]==TEST["rows"])
ck("design hashes = summary",all(fsha(f"{R}/design/{f}")==h for f,h in js(f"{R}/design/summary.json")["sha256"].items()))
T=lambda s:datetime.fromisoformat(s)
o=sorted(RUNS,key=lambda n:T(M[n]["start"]))
ck("runs do not overlap",all(T(M[a]["end"])<=T(M[b]["start"]) for a,b in zip(o,o[1:])))
ck("blocks in order",[int(n[1:3]) for n in o]==sorted(int(n[1:3]) for n in o))
import random
exp=[]
for b in range(15):
    q=(["F","B","C","D"] if b<10 else ["B","C"]); random.Random(3000+b).shuffle(q); exp+= [f"b{b:02d}_{c}" for c in q]
ck("order inside blocks = seed 3000+block",exp==o)
je=[T(js(p)["end"]) for p in glob.glob(f"{R}/judge/*/part_*.meta.json")]
ck("judge done before first run",max(je)<T(M[o[0]]["start"]),(str(min(je)),str(max(je)),M[o[0]]["start"],M[o[-1]]["end"]))
print("gaps over 60 s:",[(a,b,round((T(M[b]["start"])-T(M[a]["end"])).total_seconds()/60,1)) for a,b in zip(o,o[1:]) if (T(M[b]["start"])-T(M[a]["end"])).total_seconds()>60])
print("train_s",min(M[n]["train_s"] for n in RUNS),max(M[n]["train_s"] for n in RUNS),"last loss",min(M[n]["loss"][-1]["train_loss"] for n in RUNS),max(M[n]["loss"][-1]["train_loss"] for n in RUNS))
print("failures dir",os.listdir(f"{R}/failures"))
import numpy as np
gj=jl(f"{R}/gates/judge_batched.jsonl"); gs=jl(f"{R}/gates/student_batched.jsonl")
print("G1",np.mean([read(x["raw"])==x["saved"] for x in gj]),"G2",np.mean([read(x["raw"])==x["saved"] for x in gs]))
print("run FAILURES",bad)
