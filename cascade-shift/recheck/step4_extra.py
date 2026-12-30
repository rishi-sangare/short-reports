"""Extra numbers, computed after the run. NOT PLANNED."""
from step2_recompute import *
c=cuts('min');R=rates('min');X={'note':'computed after the run, not planned'}
print('Per hidden kind, main rule: wrong; wrong and kept (not escalated); share of all; share of the wrong')
a_=[];b_=[];tw=tk=tr=0;per=X['per_kind']={}
for k in K:
    f='hide_'+k;m=kt==k;y=ok[f,'filters'][m];e=SC[f,'test','min'][m]<c[f];w=~y;kept=w&~e
    big=np.array([okb[f,'filters'][r['rid']] for r,z in zip(test,m) if z]);ew=(e&~big).sum()
    ya=ok['all','filters'][m];ea=SC['all','test','min'][m]<c['all'];kn=[((~ok['hide_'+j,'filters'][m])&~(SC['hide_'+j,'test','min'][m]<c['hide_'+j])).mean() for j in K if j!=k]
    per[k]=dict(n=int(m.sum()),right=int(y.sum()),right_kept=int((y&~e).sum()),wrong=int(w.sum()),wrong_kept=int(kept.sum()),share_of_requests=float(kept.mean()),share_of_wrong=float(kept.sum()/w.sum()),same_measure_when_seen_nine=float(np.mean(kn)),escalated_big_wrong=int(ew),delivered_wrong=float((kept.sum()+ew)/m.sum()))
    a_.append(kept.mean());b_.append(kept.sum()/w.sum());tw+=w.sum();tk+=kept.sum();tr+=y.sum();print(f'  {k:20s}',{a:(round(100*v,1) if isinstance(v,float) else v) for a,v in per[k].items()})
X.update(right_total=int(tr),n_total=949,mean_share_of_requests=float(np.mean(a_)),mean_share_of_wrong=float(np.mean(b_)),pooled_share_of_wrong=float(tk/tw),wrong_total=int(tw),wrong_kept_total=int(tk),mean_same_measure_when_seen=float(np.mean([v['same_measure_when_seen_nine'] for v in per.values()])))
print({a:v for a,v in X.items() if a!='per_kind'})
x=rises(R);n=np.array([KJ[k]['new_syntax'] for k in K])
X['syntax']=dict(new=float(x[n].mean()),shared=float(x[~n].mean()),new_values=dict(zip(np.array(K)[n].tolist(),x[n].tolist())),shared_values=dict(zip(np.array(K)[~n].tolist(),x[~n].tolist())))
print('syntax mark',X['syntax'],'permutation p of the difference (252 splits)',np.mean([abs(x[list(s)].mean()-np.delete(x,s).mean())>=abs(x[n].mean()-x[~n].mean())-1e-12 for s in itertools.combinations(range(10),5)]))
print('--- hide_sym_any_repo');f='hide_sym_any_repo';I=np.where(kt=='sym_any_repo')[0];cc=collections.Counter()
for i in I:
    p,g=S[f,'test'][i]['pred'],S[f,'test'][i]['gold'];w=g.split('sym:')[1];g_l=g.split()[0]
    lab='sym:X repo:^go$' if p==f'sym:{w} repo:^go$' else ('sym:X repo:^other$ '+p.split('repo:')[1] if p.startswith('sym:'+w+' repo:') else 'other: '+p)
    e=SC[f,'test','min'][i]<c[f];cc[(g_l,lab,'escalated' if e else 'kept')]+=1
for a,b in cc.most_common(): print('  ',b,a)
s=SC[f,'test','min'][I];print('   median lowest token prob',np.exp(np.median(s)),'cut-off as prob',np.exp(c[f]),'zero files',sum(FS[S[f,'test'][i]['pred']][2]==0 for i in I),'gold langs',collections.Counter(S[f,'test'][i]['gold'].split()[0] for i in I))
X['sym_any_repo_patterns']={' | '.join(a):b for a,b in cc.items()}
sc0=[i for i in I if S[f,'test'][i]['pred'].startswith('sym:')]
print('how the same requests look in the pilot repo list? repo:^go$ is not one of the 12 repositories')
print('--- the 16 right answers on hidden kinds (main rule)')
for k in K:
    for i in np.where((kt==k)&ok['hide_'+k,'filters'])[0]: r=S['hide_'+k,'test'][i];print('  ',r['rid'],'| gold',r['gold'],'| pred',r['pred'],'| kept' if SC['hide_'+k,'test','min'][i]>=c['hide_'+k] else '| ESC')
print('--- big model on kinds it had no example of: most common shapes for file_named and case_exact')
for k in('file_named','case_exact_no_tests'):
    for i in np.where(kt==k)[0][:4]: r=B['hide_'+k][test[i]['rid']];print('  ',r['rid'],r['gold'],'=>',r['pred'])
    print('   has type:',sum('type:' in r['pred'] for r in B['hide_'+k].values() if r['kind']==k),'case:',sum('case:' in r['pred'] for r in B['hide_'+k].values() if r['kind']==k))
print('--- are the kinds the hidden answers turn into: share of hidden answers whose filter set equals that of another kind')
sig={k:frozenset(used(next(r['gold'] for r in test if r['kind']==k))) for k in K}
for k in K:
    z=collections.Counter()
    for i in np.where(kt==k)[0]:
        u=frozenset(used(S['hide_'+k,'test'][i]['pred']));z[' / '.join(j for j in K if j!=k and sig[j]==u) or 'none']+=1
    print('  ',k,z.most_common(4))
json.dump(X,open(P+'/recheck/extra_numbers.json','w'),indent=1)
