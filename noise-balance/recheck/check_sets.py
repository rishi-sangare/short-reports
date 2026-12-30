import sys,re,random
from collections import Counter,defaultdict
from lib import *
import pyarrow.parquet as pq
H=os.path.expanduser("~/.cache/huggingface/hub/datasets--fancyzhx--ag_news/snapshots/eb185aade064a813bc0b7f42de02595523103ca4/data/")
tr=pq.read_table(H+"train-00000-of-00001.parquet").to_pydict(); te=pq.read_table(H+"test-00000-of-00001.parquet").to_pydict()
print("dataset",len(tr["text"]),len(te["text"]))
bad=0
def ck(name,ok,info=""):
    global bad
    if not ok: bad+=1
    print(("ok  " if ok else "FAIL"),name,info)
T=TEST["rows"]
ck("test 1000 distinct",len(T)==1000==len(set(T)))
ck("test 250 per class",Counter(TEST["labels"])==Counter({c:250 for c in CL}))
ck("test labels = dataset",all(CL[te["label"][r]]==l for r,l in zip(T,TEST["labels"])))
old={x["text"].strip() for x in jl(f"{R}/old/old_test.jsonl")}
ck("no old test article in new test",not any(te["text"][r].strip() in old for r in T))
norm=lambda s:" ".join(re.findall(r"[a-z0-9]+",s.lower()))
tn={norm(te["text"][r]) for r in T}
allrows=[]
for b,d in enumerate(DES):
    rows,tru,giv=d["rows"],d["truth"],d["given"]; allrows+=rows
    ok=len(rows)==2000==len(set(rows)) and Counter(tru)==Counter({c:500 for c in CL}) and all(CL[tr["label"][r]]==t for r,t in zip(rows,tru)) and sum(t!=g for t,g in zip(tru,giv))==800 and d["noise_seed"]==1000+b
    ck(f"block {b} design",ok,dict(Counter((t,g) for t,g in zip(tru,giv) if t!=g)) if b==0 else "")
b90=js(f"{R}/design/block_90.json")["rows"]
ck("no article in two blocks (with 90)",len(set(allrows+b90))==32000)
ck("no block text equals a test text",not any(norm(tr["text"][r]) in tn for r in allrows))
ck("block texts all distinct",len({norm(tr["text"][r]) for r in allrows})==30000,len({norm(tr["text"][r]) for r in allrows}))
ho=js(f"{R}/old/old_article_hashes.json")
ho=set(ho if isinstance(ho,list) else sum([v for v in ho.values() if isinstance(v,list)],[]))
def hs(s): return [sha(x.encode()) [:n] for x in (s,s.strip(),norm(s)) for n in (64,16,12)]
ck("old hashes loaded",len(ho)>0,(len(ho),next(iter(ho))))
ck("old test hashed into old list (format check)",sum(any(h in ho for h in hs(x)) for x in old)>0,sum(any(h in ho for h in hs(x)) for x in old))
ck("no block article in old list",not any(h in ho for r in allrows for h in hs(tr["text"][r])))
# near copies: shared 8-word runs, share of the shorter text
def sh(s):
    w=norm(s).split(); return {tuple(w[i:i+8]) for i in range(max(0,len(w)-7))}
idx=defaultdict(list)
ts=[sh(te["text"][r]) for r in T]
for i,s in enumerate(ts):
    for g in s: idx[g].append(i)
worst=[]
for r in allrows:
    s=sh(tr["text"][r]); c=Counter(i for g in s for i in idx.get(g,()))
    for i,n in c.items(): worst.append((n/min(len(s),len(ts[i])),r,i))
worst.sort(reverse=True)
ck("no near copy >=30% of a test article",not worst or worst[0][0]<.3,(len(worst),worst[:3]))
sizes=[];wrong=[]
for b in range(15):
    d,S=DES[b],SETS[b]; J=judge(f"block_{b:02d}")
    assert [x["row"] for x in J]==d["rows"],b
    jd={x["row"]:read(x["raw"]) for x in J}; tru=dict(zip(d["rows"],d["truth"])); giv=dict(zip(d["rows"],d["given"]))
    F,B,C,D=[[tuple(x) for x in S[k]] for k in "FBCD"]
    kept={(r,giv[r]) for r in d["rows"] if jd[r]==giv[r]}
    p=[]
    if set(F)!=kept or len(F)!=len(kept): p.append("F != filter")
    if not len(F)==len(B)==len(C)==len(D): p.append("sizes")
    for n,X in zip("FBCD",(F,B,C,D)):
        if len({r for r,_ in X})!=len(X): p.append("repeat in "+n)
        if n!="F" and any(tru[r]!=l for r,l in X): p.append("wrong label in "+n)
        if any(r not in tru for r,_ in X): p.append("outside block "+n)
        if set(r for r,_ in X)&set(): pass
    if not([l for _,l in F]==[l for _,l in B]==[l for _,l in C]): p.append("line classes")
    for f,x in zip(F,B):
        w=tru[f[0]]!=f[1]
        if w and not(x!=f and tru[x[0]]==f[1]==x[1]==jd[x[0]] and giv[x[0]]!=tru[x[0]]): p.append("bad swap")
        if not w and x!=f: p.append("B changed a right line")
    if any(jd[r]!=l for r,l in B): p.append("B not judge-returned")
    for x,c in zip(B,C):
        nr=jd[c[0]]!=c[1]
        if (x!=c)!=nr: p.append("C/B differ rule")
    dc=Counter(l for _,l in D)
    if max(dc.values())-min(dc.values())>1: p.append("D balance")
    if S["set_seed"]!=2000+b: p.append("seed")
    w=sum(tru[r]!=l for r,l in F); sizes.append(len(F)); wrong.append(w)
    ck(f"sets block {b}",not p,(len(F),"wrong",w,dict(Counter(l for _,l in F)),"B&C overlap",len(set(B)&set(C)),"C not returned",sum(jd[r]!=l for r,l in C),"D",dict(dc),Counter(p)))
print("mean size",sum(sizes)/15,"wrong",sum(wrong)/15)
P="Classify the news article into exactly one category: World, Sports, Business, Sci/Tech.\nAnswer with the category name only.\n\nArticle: "
for n in RUNS:
    b,c=int(n[1:3]),n[4]
    p=f"{R}/text/{n}/train.jsonl"; L=jl(p); S=[tuple(x) for x in SETS[b][c]]
    raw=[(x["messages"][0]["content"],x["messages"][1]["content"]) for x in L]
    ex=[(P+tr["text"][r],l) for r,l in S]; ex2=[(P+tr["text"][r].strip(),l) for r,l in S]
    ck("text "+n,all(len(x["messages"])==2 for x in L) and (raw==ex or raw==ex2))
    m=js(f"{R}/runs/{n}.json")
    cand={"block set file":fsha(f"{R}/sets/block_{b:02d}.json")}
    hit=[k for k,v in cand.items() if v==m["set_sha"]]
    ck("set_sha "+n,bool(hit) and m["n_train"]==len(S),hit)
print("FAILURES",bad)
