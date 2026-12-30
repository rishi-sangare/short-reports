import random,re,collections
from step2_recompute import *
c=cuts('min');random.seed(3)
print('LOOSE wording');
for k,n,r in zip(kt,nlt,test):
    if k=='term_in_dir' and re.search('defin',n,re.I): print('  ',r['rid'],n)
for w in ('defin','defined|definition','where .* defined|definition','define'):
    print(w,[sum(bool(re.search(w,n,re.I)) for kk,n in zip(kt,nlt) if kk==q) for q in('term_in_dir','sym_in_dir')],[sum(bool(re.search(w,n,re.I)) for r in L('data/items.jsonl') if r['kind']==q and r['split']=='train' for n in r['nl']) for q in('term_in_dir','sym_in_dir')])
for k in K:
    f='hide_'+k;I=np.where(kt==k)[0];R=S[f,'test']
    miss=collections.Counter();extra=collections.Counter();shape=collections.Counter()
    for i in I:
        p,g=R[i]['pred'],R[i]['gold'];miss[tuple(sorted(used(g)-used(p)))]+=1;extra[tuple(sorted(used(p)-used(g)))]+=1
        shape[' '.join('"func.."' if x.startswith('"func') else '"..."' if x[0]=='"' else '('+('or' if ' or ' in x else '|' if '|' in x else '')+')' if x[0]=='(' else (x.split(':')[0]+':' if ':' in x else 'word') if not x.startswith('lang') else x for x in split(p))]+=1
    print(f'\n#### {k}: missing filters {miss.most_common(6)}\n     extra {extra.most_common(5)}\n     shapes {shape.most_common(8)}')
    for i in random.sample(list(I),8):
        r=R[i];print(f"  {r['rid']} [{'ESC ' if min(r['logprobs'])<c[f] else 'kept'} files={'same' if ok[f,'files'][i] else 'diff'} rule={'right' if ok[f,'filters'][i] else 'wrong'} minlp {min(r['logprobs']):.3f} n_files {FS[r['pred']][2]}]\n     req : {nlt[i]}\n     gold: {r['gold']}\n     pred: {r['pred'][:200]}")
