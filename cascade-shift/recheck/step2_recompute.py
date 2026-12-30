"""Own calculation from the raw records and the words of PROTOCOL.md. Imports nothing from code/."""
import json,os,re,itertools,collections,math
import numpy as np
from scipy import stats
P=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p:json.load(open(os.path.join(P,p)))
L=lambda p:[json.loads(x) for x in open(os.path.join(P,p)) if x.strip()]
KJ=J('data/kinds.json');K=list(KJ);folds=['all']+['hide_'+k for k in K]
test=L('data/test.jsonl');valid=L('data/valid.jsonl');kt=np.array([r['kind'] for r in test]);kv=np.array([r['kind'] for r in valid])
nlt=[r['nl'] for r in test];ridx={r['rid']:i for i,r in enumerate(test)}
S={(f,p):L(f'raw/small/{f}/{p}.jsonl') for f in folds for p in('test','valid')}
B={f:{r['rid']:r for r in L(f'raw/big/{f}/test.jsonl')} for f in folds[1:]}
FS={r['query']:(r['status'],r['files_key'],r['n_files']) for r in L('raw/search.jsonl')}
# ---------- right or wrong
TOK=re.compile(r'''\s*((?:"(?:\\.|[^"\\])*"|\((?:"(?:\\.|[^"\\])*"|[^()"]|\([^()]*\))*\)|[^\s"(])+|\S)''')
def split(q): return TOK.findall(q)
ALIAS={'r':'repo','f':'file','l':'lang','t':'type','c':'content'}
NAMES={'repo','file','lang','case','type','sym'}
def flt(c):
    x=re.match(r'(-?)(\w+):',c)
    if x:
        n=ALIAS.get(x[2],x[2])
        if n in NAMES: return x[1]+n
    return 'plain'
def used(q):
    s=set()
    for c in split(q):
        if c[0]=='(' and c[-1]==')': s|=used(c[1:-1])
        elif c!='or': s.add(flt(c))
    return s
def r_files(p,g): a,b=FS[p],FS[g]; return a[0]=='ok' and b[0]=='ok' and a[1]==b[1]
def r_filters(p,g):
    if not r_files(p,g) or not used(g)<=used(p): return False
    o=re.match(r'\((\w+) or (\w+)\) ',g)
    return not o or all(re.search(r'(?<!\w)'+w+r'(?!\w)',p) for w in o.groups())
def r_exact(p,g): return sorted(split(p))==sorted(split(g))
RULES={'filters':r_filters,'files':r_files,'exact':r_exact}
ok={(f,r):np.array([fn(x['pred'],x['gold']) for x in S[f,'test']]) for f in folds for r,fn in RULES.items()}
okb={(f,r):{i:fn(x['pred'],x['gold']) for i,x in B[f].items()} for f in B for r,fn in RULES.items()}
# ---------- scores
NEG=-1e9
def sc(r,kind):
    l=r['logprobs']
    if not l: return NEG
    if kind=='min': return min(l)
    if kind=='mean': return sum(l)/len(l)
    if kind=='stop': return min(l+([r['stop_logprob']] if r['stop_logprob'] is not None else []))
SC={(f,p,s):np.array([sc(r,s) for r in S[f,p]]) for f in folds for p in('test','valid') for s in('min','mean','stop')}
def cutoff(v,b=.2): v=np.sort(v); return v[math.floor(b*len(v)+1e-9)]   # position floor(.2n)+1, counted from 1
own=lambda f:np.ones(281,bool) if f=='all' else kv!=f[5:]
def cuts(s): return {f:cutoff(SC[f,'valid',s][own(f)]) for f in folds}
def rates(s,mask=None):
    c=cuts(s);m=np.ones(949,bool) if mask is None else mask
    return {f:{k:float((SC[f,'test',s][m&(kt==k)]<c[f]).mean()) for k in K} for f in folds}
def rises(R): return np.array([R['hide_'+k][k]-np.mean([R['hide_'+j][k] for j in K if j!=k]) for k in K])
def test10(x):
    n=len(x);m=x.mean();se=x.std(ddof=1)/n**.5;t=stats.t.ppf(.975,n-1)
    fl=np.array(list(itertools.product([1,-1],repeat=n)))@x/n
    return dict(n=n,mean=float(m),lo=float(m-t*se),hi=float(m+t*se),p=float((abs(fl)>=abs(m)-1e-12).mean()),t_p=float(stats.ttest_1samp(x,0).pvalue))
fm=lambda d:f"n{d['n']} mean {100*d['mean']:.2f} [{100*d['lo']:.2f}, {100*d['hi']:.2f}] p {d['p']:.5f}  (t-test p {d['t_p']:.4f})"
def auroc(s,y):
    a,b=s[y],s[~y]
    if min(len(a),len(b))<10: return None
    return float(((a[:,None]>b).sum()+.5*(a[:,None]==b).sum())/(len(a)*len(b)))
OUT={}
def main():
    c=cuts('min');R=rates('min');x=rises(R)
    OUT['cutoffs']={f:float(c[f]) for f in folds};OUT['rates']=R;OUT['rise']=dict(zip(K,map(float,x)))
    print('CUT-OFFS (min logprob), n valid, share of own valid below, test rate pooled over kinds seen')
    for f in folds:
        v=SC[f,'valid','min'][own(f)];seen=(kt!=f[5:])
        print(f'  {f:26s} {c[f]:.6f} n{len(v)} {100*(v<c[f]).mean():.2f}%  seen-kind test rate {100*(SC[f,"test","min"][seen]<c[f]).mean():.2f}%')
    print('RATES %, rows=kind, columns='+' '.join(['all']+[k[:8] for k in K]))
    for k in K: print(f'  {k:20s}',' '.join(f'{100*R[f][k]:6.1f}'+('*' if f=='hide_'+k else ' ') for f in folds))
    print('RISE');
    for k,v in zip(K,x): print(f"  {k:20s} hidden {100*R['hide_'+k][k]:6.2f}  nine {100*(R['hide_'+k][k]-v):6.2f}  rise {100*v:6.2f}  new syntax {KJ[k]['new_syntax']}")
    pr=test10(x);OUT['primary']=pr;print('PRIMARY',fm(pr))
    lo=OUT['leave_one_out']={}
    for i,k in enumerate(K): lo[k]=test10(np.delete(x,i));print('  without',k,fm(lo[k]))
    top=np.argsort(-x)[:2];OUT['drop2']=dict(test10(np.delete(x,top)),dropped=[K[i] for i in top]);print('  without two largest',OUT['drop2']['dropped'],fm(OUT['drop2']))
    a=np.argsort(-abs(x))[:2];print('  (two largest by absolute size:',[K[i] for i in a],')')
    new=np.array([KJ[k]['new_syntax'] for k in K]);OUT['new_syntax']=float(x[new].mean());OUT['old_syntax']=float(x[~new].mean())
    print('  new syntax mean',100*x[new].mean(),'range',100*x[new].min(),100*x[new].max(),'| shared syntax',100*x[~new].mean(),'range',100*x[~new].min(),100*x[~new].max())
    print('SENSITIVITY');s=OUT['sens']={}
    s['stop']=test10(rises(rates('stop')));s['mean']=test10(rises(rates('mean')))
    tr=[(d['messages'][1]['content'],d['messages'][2]['content']) for d in L('data/train/all/train.jsonl')]
    it=L('data/items.jsonl');dfn=lambda t:bool(re.search(r'defin',t,re.I))
    loose=np.array([k=='term_in_dir' and dfn(n) for k,n in zip(kt,nlt)])
    for kk in('term_in_dir','sym_in_dir'):
        T=[n for r in it if r['kind']==kk and r['split']=='train' for n in r['nl']];print('  wording check',kk,'train ask for definition',sum(map(dfn,T)),'of',len(T),'; test',sum(dfn(n) for k,n in zip(kt,nlt) if k==kk),'of',(kt==kk).sum())
    s['no_loose']=test10(rises(rates('min',~loose)))
    dk=lambda *d:test10(x[[k not in d for k in K]])
    s['no_dir']=dk('term_in_dir','sym_in_dir');s['no_or']=dk('or_terms')
    for k,v in s.items(): print(f'  {k:10s}',fm(v))
    for q in('stop','mean'): print('   rises',q,[round(100*v,1) for v in rises(rates(q))])
    print('HIDE_K MINUS ALL = part cut-off + part training');h=OUT['minus_all']={}
    for k in K:
        c2=cutoff(SC['all','valid','min'][kv!=k]);mid=float((SC['all','test','min'][kt==k]<c2).mean())
        h[k]=dict(total=R['hide_'+k][k]-R['all'][k],cut=mid-R['all'][k],train=R['hide_'+k][k]-mid);print(f"  {k:20s}",{a:round(100*b,2) for a,b in h[k].items()})
    for a in('total','cut','train'): h['mean_'+a]=test10(np.array([h[k][a] for k in K]));print('  mean',a,fm(h['mean_'+a]))
    print('HIDDEN KIND: accuracy % hidden/all/mean of nine, big, cascade, best of both, own cut; AUROC')
    H=OUT['hidden']={}
    for rule in RULES:
        H[rule]={}
        for k in K:
            f='hide_'+k;m=kt==k;ids=[r['rid'] for r,z in zip(test,m) if z]
            y=ok[f,rule][m];b=np.array([okb[f,rule][i] for i in ids]);sm=SC[f,'test','min'][m];e=sm<c[f];r=e.mean()
            srt=np.sort(sm);e2=sm<srt[int(.2*len(sm)+1e-9)]
            cas=np.where(e,b,y).mean();cand=[np.where(sm<t,b,y).mean() for t in list(srt)+[9]]
            d=dict(n=int(m.sum()),right=int(y.sum()),hidden=y.mean(),all=ok['all',rule][m].mean(),nine=np.mean([ok['hide_'+j,rule][m].mean() for j in K if j!=k]),big=b.mean(),cascade=cas,best=(b|y).mean(),
              random=y.mean()+r*(b.mean()-y.mean()),gain_per_esc=(cas-y.mean())/r if r else None,random_gain=b.mean()-y.mean(),cut20=np.where(e2,b,y).mean(),cutbest=max(cand),
              auroc=dict(min=auroc(sm,y),mean=auroc(SC[f,'test','mean'][m],y),stop=auroc(SC[f,'test','stop'][m],y),finds=auroc(np.array([FS[S[f,'test'][i]['pred']][2]>0 for i in np.where(m)[0]]).astype(float),y)),
              wrong_not_esc=float(((~y)&~e).mean()),wrong=int((~y).sum()),wrong_not_esc_n=int(((~y)&~e).sum()))
            H[rule][k]={a:(float(v) if isinstance(v,(np.floating,)) else v) for a,v in d.items()}
        print(rule)
        for k in K:
            d=H[rule][k];p=lambda a:f"{100*d[a]:5.1f}" if d[a] is not None else '  -  '
            print(f"  {k:20s} n{d['n']} right{d['right']:3d} | {p('hidden')} {p('all')} {p('nine')} | big {p('big')} casc {p('cascade')} rand {p('random')} best {p('best')} cut20 {p('cut20')} cutbest {p('cutbest')} gain/esc {p('gain_per_esc')} vs {p('random_gain')} | "+' '.join(f'{a} {v:.3f}' if v is not None else f'{a} -' for a,v in d['auroc'].items()))
        mm=OUT.setdefault('hidden_mean',{})[rule]={a:float(np.mean([H[rule][k][a] for k in K])) for a in('hidden','all','nine','big','cascade','random','best','cut20','cutbest','wrong_not_esc')}
        print('  MEAN',{a:round(100*v,2) for a,v in mm.items()})
        y=ok['all',rule];print('  AUROC min on all kinds, all model',auroc(SC['all','test','min'],y),'pooled hidden',auroc(np.concatenate([SC['hide_'+k,'test','min'][kt==k] for k in K]),np.concatenate([ok['hide_'+k,rule][kt==k] for k in K])),
          'familiar per fold',[round(auroc(SC['hide_'+k,'test','min'][kt!=k],ok['hide_'+k,rule][kt!=k]),3) for k in K])
    print('GATES G3: % right on kinds seen, pooled / mean over kinds');g=OUT['G3']={}
    for f in folds:
        seen=kt!=f[5:];g[f]={r:dict(pooled=float(ok[f,r][seen].mean()),kinds=float(np.mean([ok[f,r][kt==k].mean() for k in K if k!=f[5:]]))) for r in RULES}
        print(f'  {f:26s}',{r:(round(100*v['pooled'],2),round(100*v['kinds'],2)) for r,v in g[f].items()})
    print('G4: rate on familiar kinds (mean over kinds / pooled) and shift against the all model on same kinds');g=OUT['G4']={}
    for f in folds[1:]:
        ks=[k for k in K if k!=f[5:]];a=np.mean([R[f][k] for k in ks]);b=np.mean([R['all'][k] for k in ks]);po=(SC[f,'test','min'][kt!=f[5:]]<c[f]).mean();pa=(SC['all','test','min'][kt!=f[5:]]<c['all']).mean()
        g[f]=dict(rate=float(a),shift=float(a-b),pooled=float(po),pooled_shift=float(po-pa));print(f'  {f:26s} {100*a:.2f} shift {100*(a-b):+.2f} | pooled {100*po:.2f} shift {100*(po-pa):+.2f}')
    g['mean_shift']=float(np.mean([g[f]['shift'] for f in folds[1:]]));g['all_rate']=float(np.mean(list(R['all'].values())))
    print('  mean shift',100*g['mean_shift'],'pooled',100*np.mean([g[f]['pooled_shift'] for f in folds[1:]]),'all rate',100*g['all_rate'],'all pooled',100*(SC['all','test','min']<c['all']).mean())
    print('BIG accuracy pooled over all its answers / familiar',{r:(round(100*np.mean([v for f in B for v in okb[f,r].values()]),2),round(100*np.mean([okb[f,r][i] for f in B for i in B[f] if B[f][i]['kind']!=f[5:]]),2)) for r in RULES})
    print('STREAM average fixed rate = p*rate_K + (1-p)*familiar');g=OUT['stream']={}
    for p in(.1,.3,.6):
        q=[p*R['hide_'+k][k]+(1-p)*OUT['G4']['hide_'+k]['pooled'] for k in K];q2=[p*R['hide_'+k][k]+(1-p)*OUT['G4']['hide_'+k]['rate'] for k in K];g[str(p)]=dict(zip(K,map(float,q)));print(' ',p,'pooled familiar',round(100*np.mean(q),3),'kind-mean familiar',round(100*np.mean(q2),3),[round(100*v,1) for v in q])
    # bootstrap by query
    rng=np.random.default_rng(777);T={k:[np.where((kt==k)&(np.array([r['id'] for r in test])==i))[0] for i in sorted({r['id'] for r in test if r['kind']==k})] for k in K}
    V={k:[np.where(np.array([r['id'] for r in valid])==i)[0] for i in sorted({r['id'] for r in valid if r['kind']==k})] for k in K}
    D=[]
    for _ in range(2000):
        vi={k:np.concatenate([V[k][j] for j in rng.integers(0,15,15)]) for k in K};ti={k:np.concatenate([T[k][j] for j in rng.integers(0,50,50)]) for k in K}
        M=np.empty((10,10))
        for a,f in enumerate(K):
            c1=cutoff(SC['hide_'+f,'valid','min'][np.concatenate([vi[k] for k in K if k!=f])])
            for b,k in enumerate(K): M[a,b]=(SC['hide_'+f,'test','min'][ti[k]]<c1).mean()
        dg=np.diag(M);D.append(dg-(M.sum(0)-dg)/9)
    D=np.array(D);bb=OUT['boot']={'mean':[float(v) for v in np.percentile(D.mean(1),[2.5,97.5])]};print('BOOTSTRAP mean rise',[round(100*v,2) for v in bb['mean']])
    for i,k in enumerate(K): bb[k]=[float(v) for v in np.percentile(D[:,i],[2.5,97.5])];print(f'  {k:20s}',[round(100*v,1) for v in bb[k]])
    print('FILTER CHECK: rows that can be rebuilt from saved searches (variant query happened to be searched)')
    G=collections.defaultdict(set)
    for r in test:G[r['kind']].add(r['gold'])
    for row in J('raw/filter_check.json'):
        have=same=0
        for g0 in G[row['kind']]:
            cs=split(g0);ch=row['change'];n=None
            if ch.startswith('second'): n=[re.sub(r'^\((\w+) or \w+\)$',r'\1',x) for x in cs]
            elif ch.startswith('sym'): n=[x[4:] if x.startswith('sym:') else x for x in cs]
            else: n=[x for x in cs if flt(x)!=ch.split(':')[0]]
            for pm in itertools.permutations(n):
                q=' '.join(pm)
                if q in FS: have+=1;same+=FS[q][1]==FS[g0][1];break
        print(f"  {row['kind']:20s} {row['change']:28s} theirs {row['same_files']}/{row['queries']}  rebuilt {same}/{have}",'' if same<=row['same_files'] and have-same<=row['queries']-row['same_files'] else 'CONFLICT')
    json.dump(OUT,open(os.path.join(P,'recheck/numbers.json'),'w'),indent=1)
if __name__=='__main__': main()
