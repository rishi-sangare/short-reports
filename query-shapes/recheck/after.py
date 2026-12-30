"""Written after the results were known, not planned. Three descriptions at dose 40, unseen frames."""
import json,re,sys,collections
sys.path.insert(0,'..'); from canon import canon,has_op,clauses,is_op,op_right
T={r['rid']:r for r in map(json.loads,open('../data/test.jsonl'))}
first=lambda s:next((x.strip() for x in s.splitlines() if x.strip() and not x.strip().startswith('```')),'').strip('`').strip()
C=collections.Counter(); ex=collections.defaultdict(list)
for arm in ('spread','one'):
    for s in range(8):
        for r in map(json.loads,open(f'../raw/preds/{arm}-d40-s{s}.jsonl')):
            g=T[r['rid']]
            if '_U_' not in g['frame']: continue
            p=first(r['raw']); cp,cg=canon(p),canon(g['query']); k=(arm,g['frame'])
            C[k+('n',)]+=1
            if cp[0]=='bad': C[k+('broken',)]+=1; continue
            if g['op']=='lang' and not has_op(cp,'lang') and re.search(r'repo:\^?(go|golang|typescript|ts)\$?',p,re.I): C[k+('language written as a repository',)]+=1; ex[arm].append((r['rid'],g['request'],p))
            if g['op']=='lang' and has_op(cp,'lang') and op_right(cp,cg,'lang') and cp!=cg:
                gr={c for c in clauses(cg) if c[0]=='repo'}; pr={c for c in clauses(cp) if c[0]=='repo'}
                if gr-pr: C[k+('lang right, repository dropped',)]+=1
                if pr-gr and not gr: C[k+('lang right, repository added',)]+=1
            if g['op']=='or':
                names=re.findall(r'[A-Za-z0-9_]{6,}',re.sub(r'(repo|file):\S+','',g['query'])); kept=sum(n in p for n in names)
                C[k+(f'names kept {kept} of {len(names)}',)]+=1
for k,v in sorted(C.items()): print(*k,v)
for a in ex: print(a,len(ex[a])); [print('  ',e) for e in ex[a][:3]]
