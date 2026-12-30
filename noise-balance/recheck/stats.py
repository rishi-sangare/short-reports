import numpy as np
from scipy import stats
from collections import Counter,defaultdict
from lib import *
out={}
gold=np.array(TEST["labels"]); n=len(gold)
P={r:[read(x["raw"]) for x in jl(f"{R}/preds/{r}.jsonl")] for r in RUNS}
ok={r:np.array([p==g for p,g in zip(P[r],gold)]) for r in RUNS}
print("unreadable student answers",sum(p is None for r in RUNS for p in P[r]), "raw not exactly a label",sum(x["raw"] not in CL for r in RUNS for x in jl(f"{R}/preds/{r}.jsonl")))
acc={r:100*ok[r].mean() for r in RUNS}
print("\nACCURACY"); 
for b in range(15): print(b,*[f"{c} {acc[f'b{b:02d}_{c}']:.1f}" for c in "FBCD" if f"b{b:02d}_{c}" in acc])
def ti(x,nm=""):
    x=np.asarray(x,float); k=len(x); m=x.mean(); s=x.std(ddof=1); h=stats.t.ppf(.975,k-1)*s/k**.5; t=m/(s/k**.5)
    r=dict(n=k,mean=m,sd=s,lo=m-h,hi=m+h,p=2*stats.t.sf(abs(t),k-1)); out[nm]=r
    print(f"{nm:44s} n={k} mean {m:+.3f} SD {s:.3f} CI [{m-h:+.3f}, {m+h:+.3f}] p={r['p']:.4g} pos {sum(x>0)} neg {sum(x<0)}"); return r
for c in "FBCD":
    v=[acc[r] for r in RUNS if r[4]==c and int(r[1:3])<10]; print(c,"blocks 0-9 mean %.3f sd %.3f"%(np.mean(v),np.std(v,ddof=1)),"min/max",min(v),max(v))
for c in "BC":
    v=[acc[r] for r in RUNS if r[4]==c]; print(c,"15 blocks mean %.3f sd %.3f"%(np.mean(v),np.std(v,ddof=1)))
O=lambda c,bl:np.array([ok[f"b{b:02d}_{c}"] for b in bl],float)*100
A15,A10=range(15),range(10)
dm=O("C",A15)-O("B",A15); d=dm.mean(1)
print("\nPRIMARY diffs",np.round(d,1)); r=ti(d,"C-B 15")
sg=np.array([[1 if i>>j&1 else -1 for j in range(15)] for i in range(2**15)]); pp=(np.abs(sg@d)>=abs(d.sum())-1e-9).mean(); print("sign-flip p",pp)
t_sig=r["lo"]>0 or r["hi"]<0
rng=np.random.default_rng(0)
cl=[np.where(gold==c)[0] for c in CL]
def boot(D,blocks,strat,N=10000):
    k,m=D.shape; o=[]
    for _ in range(N):
        a=np.concatenate([rng.choice(c,len(c)) for c in cl]) if strat else rng.integers(0,m,m)
        w=np.bincount(a,minlength=m); q=D@w/m
        o.append(q[rng.integers(0,k,k)].mean() if blocks else q.mean())
    return np.percentile(o,[2.5,97.5])
for st in(False,True):
    print("bootstrap blocks+articles strat",st,boot(dm,True,st).round(3)," articles only",boot(dm,False,st).round(3))
bt=boot(dm,True,False)
print("fragile1",(pp<.05)!=t_sig,"fragile2",bool(t_sig and bt[0]<=0<=bt[1]))
print("reading:", "above 0" if r["lo"]>0 else "below 0" if r["hi"]<0 else "null inside +-3" if r["lo"]>-3 and r["hi"]<3 else "not settled")
print("\nSTEPS blocks 0-9")
S={c:O(c,A10).mean(1) for c in "FBCD"}
s1,s2,s3=S["B"]-S["F"],S["C"]-S["B"],S["D"]-S["C"]
ti(s1,"B-F");ti(s2,"C-B 10");ti(s3,"D-C");ti(S["D"]-S["F"],"D-F")
ti(s1-s2,"(B-F)-(C-B)");ti(s3-s2,"(D-C)-(C-B)");ti(s1-s3,"(B-F)-(D-C)")
print("\nTEST SPLIT")
jraw=[x["raw"] for x in judge("test")]
for nm,rd in(("rule",read),("literal",read_literal)):
    jt=[rd(x) for x in jraw]; miss=np.array([a!=g for a,g in zip(jt,gold)])
    print(nm,"not returned",miss.sum(),"by class",{c:int((miss&(gold==c)).sum()) for c in CL},"unreadable",{c:sum(a is None and g==c for a,g in zip(jt,gold)) for c in CL})
    ti(dm[:,miss].mean(1),nm+" C-B not returned"); ti(dm[:,~miss].mean(1),nm+" C-B returned"); ti(dm[:,miss].mean(1)-dm[:,~miss].mean(1),nm+" gap between groups")
    for c in "BC": q=O(c,A15); print("   level",c,"not ret %.3f ret %.3f"%(q[:,miss].mean(),q[:,~miss].mean()))
    for c in "FBCD": q=O(c,A10); print("   level blocks0-9",c,"not ret %.3f ret %.3f"%(q[:,miss].mean(),q[:,~miss].mean()))
    if nm=="rule":
        ms=miss; jts=jt
        for c in CL:
            for g,mm in(("notret",miss),("ret",~miss)):
                k=mm&(gold==c); 
                if k.sum(): ti(dm[:,k].mean(1),f"C-B {c} {g} (m={k.sum()})")
print("judge confusion on test",sorted(Counter((g,str(a)) for g,a in zip(gold,jts)).items()))
print("\nRECALL")
for c in CL:
    k=gold==c; ti(dm[:,k].mean(1),"recall C-B 15 "+c)
    print("   levels 15 blocks B %.2f C %.2f"%(O("B",A15)[:,k].mean(),O("C",A15)[:,k].mean())," blocks 0-9",{x:round(O(x,A10)[:,k].mean(),2) for x in "FBCD"})
    for a,b in("BF","CB","DC","DF"): ti((O(a,A10)-O(b,A10))[:,k].mean(1),f"   recall {a}-{b} 10 {c}")
print("\nJUDGE ON TRAINING ARTICLES")
tot=defaultdict(Counter); drop=defaultdict(Counter); inC=defaultdict(Counter); F=Counter(); conf=Counter(); caught=[]; Fc=[]
for b in range(15):
    de=DES[b]; jd=dict(zip(de["rows"],[read(x["raw"]) for x in judge(f"block_{b:02d}")])); t=dict(zip(de["rows"],de["truth"]))
    kind=lambda r:"right" if jd[r]==t[r] else "unreadable" if jd[r] is None else "other class"
    for r_,g in zip(de["rows"],de["given"]):
        tot[t[r_]][kind(r_)]+=1
        if g==t[r_] and jd[r_]!=g: drop[t[r_]][kind(r_)]+=1
        if g!=t[r_] and jd[r_]==g: conf[(t[r_],g)]+=1
    for r_,l in SETS[b]["C"]: inC[l][kind(r_)]+=1
    w=sum(t[r_]!=l for r_,l in SETS[b]["F"]); caught.append(100*(800-w)/800); Fc.append([sum(l==c for _,l in SETS[b]["F"]) for c in CL])
for nm,x in(("all",tot),("dropped correct",drop),("in C",inC)): print(nm,{c:dict(x[c]) for c in CL},"sum",dict(sum(x.values(),Counter())))
print("wrong labels kept",sum(conf.values()),"of 12000; caught mean %.3f%% min %.2f max %.2f"%(np.mean(caught),min(caught),max(caught)))
e=[100*(1-c/100)*800/sum(f) for c,f in zip(caught,Fc)]; print("leftover error rate in F mean %.3f min %.3f max %.3f; pooled %.3f"%(np.mean(e),min(e),max(e),100*sum(conf.values())/np.sum(Fc)))
print("true->labelled wrong labels kept",conf.most_common())
Fc=np.array(Fc); print("F class counts mean",Fc.mean(0),"min",Fc.min(0),"max",Fc.max(0),"size mean",Fc.sum(1).mean())
o=jl(R+"/old/judge-3b-zero-shot.jsonl"); og=[x["gold"] for x in o]; op=[read(x["raw"]) for x in o]; N=Counter(og); cf=Counter(zip(og,op))
print("PREDICTED counts",[round(500*.6*cf[k,k]/N[k]+sum(500*.4/3*cf[j,k]/N[j] for j in CL if j!=k),2) for k in CL], "old N",N)
json.dump({"acc":acc,"ti":out},open(f"{R}/recheck/mine.json","w"),indent=1)
