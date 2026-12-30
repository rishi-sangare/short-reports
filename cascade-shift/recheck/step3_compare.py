"""Compare results/, tables and gates value by value with my own numbers."""
import csv,sys
from step2_recompute import *
T=J('results/results.json');cnt=collections.Counter();bad=[];sec='?'
def cmp(path,theirs,mine,tol=None):
    cnt[sec,'n']+=1
    if theirs is None or mine is None or isinstance(theirs,(str,bool)) or isinstance(mine,(str,bool)): ok_=(theirs==mine)
    else: ok_=abs(theirs-mine)<=(tol or 1.01e-6)
    cnt[sec,'ok' if ok_ else 'BAD']+=1
    if not ok_: bad.append((sec,path,theirs,mine))
def D10(path,th,x,p=True):
    t=test10(x)
    for a in('mean','lo','hi','n'): cmp(path+'.'+a,th[a],t[a])
    cmp(path+'.sd',th['sd'],float(np.std(x,ddof=1)))
    if p and 'sign_flip_p' in th: cmp(path+'.p',th['sign_flip_p'],t['p'])
c=cuts('min');R=rates('min');x=rises(R)
sec='thresholds, rates, primary'
for f in folds: cmp('th '+f,T['settings']['thresholds'][f],float(c[f]))
for row in csv.DictReader(open(P+'/results/tables/rates.csv')):
    cmp('csv th',float(row['threshold']),float(c[row['model']]))
    for k in K: cmp(f"rate {row['model']} {k}",float(row[k]),R[row['model']][k])
p=T['primary'];D10('primary',p['primary'],x);cmp('p',p['sign_flip_p'],test10(x)['p'])
D10('without2',p['without_two_largest'],np.delete(x,np.argsort(-x)[:2]));cmp('verdict',p['verdict'],'rise')
for k,v in zip(K,x):
    q=p['per_kind'][k];cmp(k,q['rise'],v);cmp(k,q['rate_hidden'],R['hide_'+k][k]);cmp(k,q['rate_seen_nine_models'],R['hide_'+k][k]-v)
for row,k,v in zip(csv.DictReader(open(P+'/results/tables/primary.csv')),K,x): cmp('csv '+k,float(row['rise']),v);cmp('csv',float(row['rate_hidden']),R['hide_'+k][k]);cmp('csv',float(row['rate_seen_nine_models']),R['hide_'+k][k]-v);cmp('csv',row['new_syntax'],str(KJ[k]['new_syntax']))
sec='gates';G=T['gates'];r2=L('raw/repeat/all.jsonl');cmp('G2n',G['G2_repeatable']['n'],len(r2));cmp('G2',G['G2_repeatable']['same'],sum(a['tokens']==b['tokens'] and abs(min(a['logprobs'])-min(b['logprobs']))<.001 for a,b in zip(r2,S['all','test'])))
for r in RULES:
    for f in folds: cmp('G3 '+r+f,G['G3_small_model_works']['accuracy_on_kinds_it_saw'][r][f],float(ok[f,r][kt!=f[5:]].mean()));cmp('acc '+r+f,T['exploratory']['accuracy_all_test_requests'][r][f],float(ok[f,r].mean()))
g=G['G4_familiar_rate_steady'];fam={f:np.mean([R[f][k] for k in K if k!=f[5:]]) for f in folds[1:]}
for f in fam: cmp('G4 '+f,g['rate_per_fold'][f],fam[f])
cmp('G4 shift',g['mean_shift'],np.mean([fam[f]-np.mean([R['all'][k] for k in K if k!=f[5:]]) for f in fam]));cmp('G4 all',g['all_model_rate'],np.mean(list(R['all'].values())))
for a in('unstable','incomplete'): cmp('G5',G['G5_search_stable'][a],0)
cmp('G5n',G['G5_search_stable']['n'],len(FS))
for k_,v in G.items(): cmp(k_,v['pass'],True)
e=J('gates/early.json');cmp('early',e['G3']['same_files_accuracy'],round(float(ok['all','files'].mean()),4));cmp('early',e['G2']['same'],64);f_=J('gates/final.json');cmp('final',f_['G5']['queries'],len(FS));cmp('final',f_['G1']['missing']==[],True)
sec='sensitivity';E=T['exploratory'];se=E['sensitivity']
loose=np.array([k=='term_in_dir' and bool(re.search('defin',n,re.I)) for k,n in zip(kt,nlt)])
ks=lambda *d:[k for k in K if k not in d]
X={'primary':(x,K),'score counts the stop token':(rises(rates('stop')),K),'score is the mean log probability':(rises(rates('mean')),K),'without the loosely worded term_in_dir requests':(rises(rates('min',~loose)),K),
 'without term_in_dir and sym_in_dir':(x[[k in ks('term_in_dir','sym_in_dir') for k in K]],ks('term_in_dir','sym_in_dir')),'without or_terms':(x[:9],K[:9])}
cs={r['change']:r for r in csv.DictReader(open(P+'/results/tables/sensitivity.csv'))}
for n,(v,kk) in X.items():
    D10(n,se[n],v)
    for k,z in zip(kk,v): cmp(n+k,se[n]['per_kind'][k],z);cmp('csv',float(cs[n][k]),z)
    cmp('csv',float(cs[n]['mean']),v.mean());cmp('csv',float(cs[n]['sign_flip_p']),test10(v)['p']);cmp('csv',float(cs[n]['lo']),test10(v)['lo']);cmp('csv',float(cs[n]['hi']),test10(v)['hi'])
sec='hidden minus all, leave one out, syntax'
tot=np.array([R['hide_'+k][k]-R['all'][k] for k in K]);cu=np.array([(SC['all','test','min'][kt==k]<cutoff(SC['all','valid','min'][kv!=k])).mean()-R['all'][k] for k in K])
sp=E['split_of_hidden_minus_all'];D10('tot',sp['hidden_minus_all'],tot);D10('tot',p['hidden_minus_all'],tot);D10('cut',sp['threshold_part'],cu);D10('train',sp['training_part'],tot-cu)
for i,row in enumerate(csv.DictReader(open(P+'/results/tables/hidden_minus_all.csv'))):
    for a,v in(('rate_hidden',R['hide_'+K[i]][K[i]]),('rate_all_model',R['all'][K[i]]),('hidden_minus_all',tot[i]),('threshold_part',cu[i]),('training_part',tot[i]-cu[i])): cmp('csv'+a,float(row[a]),v)
for i,k in enumerate(K): cmp('loo '+k,E['leave_one_kind_out_mean'][k],np.delete(x,i).mean())
new=np.array([KJ[k]['new_syntax'] for k in K]);cmp('syn',E['by_syntax']['syntax no other kind has']['mean_rise'],x[new].mean());cmp('syn',E['by_syntax']['syntax seen in other kinds']['mean_rise'],x[~new].mean())
sec='hidden kind table';cr=list(csv.DictReader(open(P+'/results/tables/hidden_kind.csv')))
for i,h in enumerate(E['hidden_kind']):
    k,r=h['kind'],h['right_means'];f='hide_'+k;m=kt==k;I=np.where(m)[0];cmp('n',h['n_requests'],int(m.sum()))
    for nm,g_ in(('hidden',f),('seen','all')):
        y=ok[g_,r][m];cmp(nm,h[nm+'_accuracy'],y.mean());cmp(nm,h[nm+'_n_right'],int(y.sum()));cmp(nm,h[nm+'_n_wrong'],int((~y).sum()))
        for a,s in(('min','min'),('mean','mean'),('min_stop','stop')): cmp(f'{k} {r} {nm} auroc {a}',h[f'{nm}_auroc_{a}'],auroc(SC[g_,'test',s][m],y))
        cmp(f'{k} {r} {nm} auroc found',h[nm+'_auroc_found'],auroc(np.array([float(FS[S[g_,'test'][j]['pred']][2]>0) for j in I]),y))
    y=ok[f,r][m].astype(float);b=np.array([okb[f,r][test[j]['rid']] for j in I],float);s=SC[f,'test','min'][m];e=s<c[f];e2=s<cutoff(s)
    for a,v in(('seen_accuracy_nine_models',np.mean([ok['hide_'+j,r][m].mean() for j in K if j!=k])),('big_accuracy',b.mean()),('best_of_both',np.maximum(b,y).mean()),('escalation_rate',e.mean()),('cascade_accuracy',np.where(e,b,y).mean()),
      ('random_same_rate_accuracy',y.mean()+e.mean()*(b-y).mean()),('gain_per_escalated',(b-y)[e].mean()),('gain_per_random',(b-y).mean()),('own_threshold_accuracy',np.where(e2,b,y).mean()),('own_threshold_rate',e2.mean())): cmp(f'{k} {r} {a}',h[a],v)
    for a,v in h.items():
        if isinstance(v,(int,float)): cmp('csv = json '+a,float(cr[i][a]),v)
sec='filter table';fc=J('raw/filter_check.json');cmp('fc',E['filter_check']==fc,True)
for a,b in zip(csv.DictReader(open(P+'/results/tables/filter_check.csv')),fc): cmp('fc',int(a['same_files']),b['same_files'])
Pt={('file_named','type: left out'):50,('case_exact_no_tests','case: left out'):49,('sym_any_repo','lang: left out'):45,('error_not_tests','-file: left out'):35,('case_exact_no_tests','-file: left out'):27,('or_terms','second name left out'):4}
for b in fc:
    if (b['kind'],b['change']) in Pt: cmp('plan table',b['same_files'],Pt[b['kind'],b['change']])
exact_n=(sum(v for (a,b),v in cnt.items() if b=='n'),sum(v for (a,b),v in cnt.items() if b=='ok'))
sec='streams by arithmetic (tolerance 0.006, theirs is random)';mxd=0
for s in E['streams']:
    k,m_,r=s['hidden'],s['mix'],s['right_means'];f='hide_'+k
    ans=np.array([t['rid'] in B[f] for t in test]);N=ans&(kt==k);F=ans&(kt!=k);es=SC[f,'test','min']<c[f];b=np.array([okb[f,r].get(t['rid'],0) for t in test],float);y=ok[f,r].astype(float)
    mixv=lambda v:m_*v[N].mean()+(1-m_)*v[F].mean()
    for a,v in(('fixed_rate',mixv(es.astype(float))),('small_only',mixv(y)),('big_only',mixv(b)),('fixed_accuracy',mixv(np.where(es,b,y))),('fixed_rate_on_new',es[N].mean())):
        cmp(f'{k} {m_} {r} {a}',s[a],v,.006);mxd=max(mxd,abs(s[a]-v))
print('largest stream difference',mxd)
OUT_stream={}
for m_ in(.1,.3,.6):
    rows=[s for s in E['streams'] if s['mix']==m_ and s['right_means']=='filters'];mine=[]
    for k in K:
        f='hide_'+k;ans=np.array([t['rid'] in B[f] for t in test]);es=SC[f,'test','min']<c[f];mine.append(m_*es[kt==k].mean()+(1-m_)*es[ans&(kt!=k)].mean())
    OUT_stream[m_]=float(np.mean(mine));print('mix',m_,'mean fixed rate theirs',np.mean([s['fixed_rate'] for s in rows]),'mine',np.mean(mine),'| running rate',np.mean([s['running_rate'] for s in rows]),'fixed acc',np.mean([s['fixed_accuracy'] for s in rows]),'running acc',np.mean([s['running_accuracy'] for s in rows]))
print('familiar subset rate (answered by big) per model',[round(100*(SC['hide_'+k,'test','min']<c['hide_'+k])[np.array([t['rid'] in B['hide_'+k] for t in test])&(kt!=k)].mean(),2) for k in K])
mine=J('recheck/numbers.json')['boot'];print('bootstrap mean theirs',p['mean_ci_query_bootstrap'],'mine',mine['mean'],'largest per-kind end difference',max(abs(a-b) for k in K for a,b in zip(p['per_kind'][k]['rise_ci_query_bootstrap'],mine[k])))
print('exact comparisons (all but streams and bootstrap):',exact_n)
for s_ in dict.fromkeys(a for a,b in cnt): print(f"  {s_:60s} compared {cnt[s_,'n']} match {cnt[s_,'ok']} mismatch {cnt[s_,'BAD']}")
print('MISMATCHES',len(bad));[print('  ',b) for b in bad[:60]]
sys.path.insert(0,P+'/code');import common
n=d=0
for f in folds:
    for src in([(r['pred'],r['gold']) for r in S[f,'test']],[(r['pred'],r['gold']) for r in B.get(f,{}).values()]):
        for a,g0 in src:
            n+=1;t=(FS[a][0]=='ok' and FS[a][1]==FS[g0][1]);th=(t and common.keeps_filters(a,g0),t,common.clauses(a)==common.clauses(g0))
            me=tuple(bool(fn(a,g0)) for fn in RULES.values())
            if th!=me: d+=1;print('  RULE DIFF',th,me,a,'||',g0)
print('answers judged',n,'judged differently by my rules',d)
