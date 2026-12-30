"""Written after the results were known. Compares results.json (main) with out/recompute.json (written blind). Tolerance: rounding of the main file."""
import json
a=json.load(open('../results.json')); b=json.load(open('out/recompute.json')); n=bad=0
def eq(name,x,y,tol=6e-5):
    global n,bad; n+=1
    if abs(x-y)>tol: bad+=1; print('DIFF',name,x,y)
def cmp(name,m,s):
    for k,j in (('spread','spread'),('one_frame','one'),('difference','diff'),('se','se'),('p','p')): eq(name+k,m[k],s[j])
    for i,k in enumerate(('lo','hi')): eq(name+k,m['ci95'][i],s[k])
    for i,(x,y) in enumerate(zip(m['seed_differences'],s['seed_diffs'],strict=True)): eq(f'{name}seed{i}',x,y)
E=b['primary']['exact']; O=b['operator_clause']['diff']
cmp('primary ',a['primary'],E['pooled']); eq('signflip',a['primary']['p_signflip_not_used'],b['primary']['sign_flip_p'])
for o in ('or','notest','lang'): cmp('primary '+o+' ',a['by_operator'][o],E[o]); cmp('clause '+o+' ',a['operator_clause'][o],O[o])
cmp('clause all ',a['operator_clause']['all'],O['pooled'])
for arm in ('spread','one'):
    for o in ('or','notest','lang'):
        for k,(x,y) in enumerate(zip(a['answer_kinds'][f'{arm}:{o}'].values(),b['kinds'][f'{arm}-d40/{o}']['counts'],strict=True)): eq(f'kinds {arm} {o} {k}',x,y)
arms={'zero-0':'zero-d0','one-12':'one-d12','spread-12':'spread-d12','one-40':'one-d40','spread-40':'spread-d40','one-160':'one-d160','spread-160':'spread-d160'}
for x,y in arms.items():
    m=a['dose_curve'][x]; s=b['dose_curve'][y]; mean=lambda v:sum(v)/len(v)
    eq('dose '+x,mean(m['unseen']),s['mean'],2e-4); 
    for o in ('or','notest','lang'): eq('dose '+x+o,mean(m[o]),s['by_op'][o],2e-4)
eq('gate1',a['gates']['gate1_old_shapes']['p'],b['gates']['gate1']['old_exact_seed0'])
for o,k in (('or','blind_or'),('notest','blind_notest'),('lang','blind_lang')): eq('blind '+o,a['blind_to_dropped_operator'][o]['k'],b['same_files'][k]['same'])
v=b['primary']['verdict']; n+=2; bad+=(a['primary']['verdict']!='spread_better')+(v['outcome']!='spread better'); print('verdicts:',a['primary']['verdict'],'|',v['outcome'],'| stuck',v['stuck'])
print(n,'values compared,',bad,'differ')
