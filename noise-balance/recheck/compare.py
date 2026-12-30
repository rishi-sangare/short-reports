"""Compare my numbers (recomputed here from raw files) with every number in results.json."""
import numpy as np, io, contextlib
from itertools import product
with contextlib.redirect_stdout(io.StringIO()):
    from stats import *
T=js(f"{R}/results.json"); bad=[]; cnt=0; rowsout=[]
def eq(nm,mine,theirs,tol=1e-6):
    global cnt
    a,b=np.ravel(np.array(mine,float)),np.ravel(np.array(theirs,float)); cnt+=len(b)
    rowsout.extend((nm,i,x,y) for i,(x,y) in enumerate(zip(a,b)))
    if a.shape!=b.shape or not np.allclose(a,b,atol=tol,rtol=1e-6): bad.append((nm,mine,theirs))
def flip(x):
    x=np.asarray(x,float); s=np.array(list(product((1,-1),repeat=len(x)))); return (abs(s@x)>=abs(x.sum())-1e-7).mean()
def pr(nm,x,t):
    with contextlib.redirect_stdout(io.StringIO()): m=ti(x,"tmp")
    for k,v in(("n",m["n"]),("mean",m["mean"]),("sd",m["sd"]),("ci95",[m["lo"],m["hi"]]),("p_t",m["p"]),("p_signflip",flip(x)),("positive",sum(np.asarray(x)>1e-9)),("negative",sum(np.asarray(x)<-1e-9))): eq(nm+"/"+k,v,t[k])
    eq(nm+"/diffs",x,t["diffs"],6e-5)
used=set()
pr("primary",d,T["primary"]); eq("accB",O("B",A15).mean(1),T["primary"]["accuracy_B"]); eq("accC",O("C",A15).mean(1),T["primary"]["accuracy_C"])
ks=T["key_secondary"]
for k,m in(("not_returned",ms),("returned",~ms)):
    t=ks["by_judge_on_test_article"][k]; eq(k+"/articles",m.sum(),t["articles"]); eq(k+"/B",O("B",A15)[:,m].mean(),t["B"]); eq(k+"/C",O("C",A15)[:,m].mean(),t["C"]); pr(k,dm[:,m].mean(1),t["C-B"])
    for c in CL:
        q=m&(gold==c); t2=T["exploratory"]["by_class_and_judge"][c].get(k)
        if q.any(): eq("cls",q.sum(),t2["articles"]); pr(f"cls {c} {k}",dm[:,q].mean(1),t2["C-B"])
for c in CL: pr("recall "+c,dm[:,gold==c].mean(1),ks["recall_C-B"][c])
E_=T["exploratory"]
st={"B-F":s1,"C-B":s2,"D-C":s3,"D-F":S["D"]-S["F"]}
for k in st: pr("step "+k,st[k],E_["steps"][k])
for k,x in(("(B-F) - (C-B)",s1-s2),("(D-C) - (C-B)",s3-s2),("(B-F) - (D-C)",s1-s3)): pr("gap "+k,x,E_["step_gaps"][k])
for k,v in E_["recall_diffs"].items():
    for c in CL: pr(f"recdiff {k} {c}",(O(k[0],A10)-O(k[2],A10))[:,gold==c].mean(1),v[c])
for c in "FBCD":
    a=O(c,A10).mean(1); t=T["accuracy"][c]; eq("acc"+c,[a.mean(),a.std(ddof=1)],[t["mean"],t["sd"]]); eq("accpb"+c,a,t["per_block"])
    for l in CL: eq("rec"+c+l,O(c,A10)[:,gold==l].mean(),T["recall"][c][l])
    eq("unread"+c,0,T["unreadable"][c]); eq("notexact"+c,0,T["not_exact_label"][c])
F_=T["filter"]
def ms3(pairs): return {l:[sum(t==l for _,t in pairs),sum(a is not None and a!=l for a,t in pairs if t==l),sum(a is None for a,t in pairs if t==l)] for l in CL}
def cm(nm,mine,t):
    for l in CL: eq(nm+l,mine[l],[t[l][k] for k in("articles","another_class","unreadable")])
sums={k:{l:np.zeros(3) for l in CL} for k in("not_returned_block","not_returned_dropped_correct","not_returned_C")}
err=[];nr=[];keptm=[]
for b in range(15):
    f=F_["per_block"][str(b)] ; de=DES[b]; SS=SETS[b]
    jd=dict(zip(de["rows"],[read(x["raw"]) for x in judge(f"block_{b:02d}")])); t=dict(zip(de["rows"],de["truth"])); g=dict(zip(de["rows"],de["given"]))
    fs=SS["F"]; k=[sum(l==c for _,l in fs) for c in CL]; keptm.append(k)
    w=sum(t[r_]!=l for r_,l in fs); eq("n",len(fs),f["n"]); eq("kept",k,f["kept_by_label"]); eq("wrong",w,f["wrong"]); eq("wb",800,f["wrong_labels_before"])
    good=[r_ for r_ in t if t[r_]==g[r_]]; eq("cd",sum(jd[r_]!=t[r_] for r_ in good),f["correct_dropped"])
    eq("conf",[[sum(t[r_]==x and l==y and x!=y for r_,l in fs) for y in CL] for x in CL],f["leftover_true_by_given"])
    eq("jr",[np.mean([jd[r_]==c for r_ in t if t[r_]==c]) for c in CL],f["judge_recall"])
    for nm,m in(("not_returned_block",ms3([(jd[r_],t[r_]) for r_ in t])),("not_returned_dropped_correct",ms3([(jd[r_],t[r_]) for r_ in good])),("not_returned_C",ms3([(jd[r_],l) for r_,l in SS["C"]]))):
        cm(nm,m,f[nm])
        for l in CL: sums[nm][l]+=m[l]
    e=w/len(fs); err.append(e); eq("err",[e,0,0,0],[f["error_rate"][c] for c in "FBCD"])
    s_=sum(jd[r_]!=l for r_,l in SS["C"]); nr.append(s_/len(fs)); eq("nr",nr[-1],f["not_returned_share_C"]); eq("pos",s_,f["positions_changed_B_to_C"])
for k in sums: cm("sum "+k,sums[k],F_["not_returned"][k])
cm("judge_on_test",ms3(list(zip(jts,gold))),T["judge_on_test"])
pred=np.array([500*.6*cf[k,k]/N[k]+sum(500*.4/3*cf[j,k]/N[j] for j in CL if j!=k) for k in CL])
eq("pred",pred,F_["predicted_kept"]); eq("mk",np.mean(keptm,0),F_["mean_kept"]); eq("mae",np.abs(np.array(keptm)-pred).mean(),F_["mean_abs_error_of_prediction"]); eq("er",np.mean(err),F_["mean_error_rate_F"])
eq("G4",np.mean(nr),T["gate_G4"]["not_returned_share_C"]); eq("G4file",nr,js(f"{R}/gates/g4.json")["not_returned_share_C"])
def leaves(o): return sum(map(leaves,o.values())) if isinstance(o,dict) else sum(map(leaves,o)) if isinstance(o,list) else int(isinstance(o,(int,float)) and not isinstance(o,bool))
print("numbers in results.json",leaves(T),"compared",cnt); print("MISMATCHES",len(bad)); [print(x) for x in bad]
print("bootstrap theirs",T["primary"]["bootstrap"],"mine unstratified",bt,"mean_kept",F_["mean_kept"],"mae",F_["mean_abs_error_of_prediction"],"err",np.mean(err),"G4",np.mean(nr))

import csv
with open(f"{R}/recheck/all_numbers.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["quantity","index","mine","theirs"]); w.writerows(rowsout)
