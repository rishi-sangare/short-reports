"""Independent integrity check of the raw records. Reads only."""
import json,os,re,hashlib,collections,itertools,sys
P=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p:json.load(open(os.path.join(P,p)))
L=lambda p:[json.loads(x) for x in open(os.path.join(P,p)) if x.strip()]
sha=lambda p:hashlib.sha256(open(os.path.join(P,p),'rb').read()).hexdigest()
def say(n,ok,x=''): print(('OK   ' if ok else 'FAIL ')+n,x)
m=J('data/manifest.json')
bad=[f for f,h in m['sha256'].items() if sha('data/'+f)!=h]
say('data hashes',not bad,f"{len(m['sha256'])} files, bad {bad}")
say('source hash',sha('data/source/old_split.jsonl')==m['source_sha256'])
items=L('data/items.jsonl');test=L('data/test.jsonl');valid=L('data/valid.jsonl')
old={r['id']:r for r in L('data/source/old_split.jsonl')}
K=list(J('data/kinds.json'))
folds=['all']+['hide_'+k for k in K]
say('counts',(len(items),len(test),len(valid))==(2501,949,281),(len(items),len(test),len(valid)))
print('  splits',collections.Counter(r['split'] for r in items),'unique ids',len({r['id'] for r in items}))
byid={r['id']:r for r in items}
say('test ids split=test',all(byid[r['id']]['split']=='test' and byid[r['id']]['query']==r['gold'] and byid[r['id']]['kind']==r['kind'] for r in test))
say('valid ids split=valid',all(byid[r['id']]['split'] in('valid','val') and byid[r['id']]['query']==r['gold'] for r in valid))
q={s:{r['query'] for r in items if r['split']==s} for s in {r['split'] for r in items}}
for a,b in itertools.combinations(q,2):
    say(f'query overlap {a}/{b}',not q[a]&q[b],f"exact {len(q[a]&q[b])}, ignoring case {len({x.lower() for x in q[a]}&{x.lower() for x in q[b]})}")
# phrasing overlap and same clauses in other order
nl={s:{x.lower().strip() for r in items if r['split']==s for x in r['nl']} for s in q}
for a,b in itertools.combinations(nl,2): print('  same request text',a,b,len(nl[a]&nl[b]))
for name,S in(('test',test),('valid',valid)):
    c=collections.Counter(r['id'] for r in S)
    per=collections.Counter(r['kind'] for r in S);qk=collections.Counter(byid[i]['kind'] for i in c)
    say(f'{name}: both phrasings together',all(len(byid[i]['nl'])==n for i,n in c.items()),f"queries {len(c)}, queries per kind {set(qk.values())}, req per kind {min(per.values())}-{max(per.values())}, unique rid {len({r['rid'] for r in S})}")
print('  test reqs whose text matches items nl:',sum(r['nl'] in byid[r['id']]['nl'] for r in test),'of',len(test))
print('  held-out repos in test/valid',[r['id'] for r in test+valid if byid[r['id']]['repo'] in('etcd','vitest')])
print('  pilot test origin among test/valid by kind',collections.Counter((byid[i]['kind'],old[i].get('split',byid[i].get('old_split'))) for i in {r['id'] for r in test+valid}))
heldq={x.lower() for r in test+valid for x in[r['gold']]}
heldn={r['nl'].lower() for r in test+valid}
testq={r['gold'].lower() for r in test}
print('--- training files')
q2kind={r['query']:r['kind'] for r in items}
feat=lambda s:(s.count('lang:')>0,)
SIG={'sym_any_repo':r'^lang:\S+ sym:','file_named':r'type:file','case_exact_no_tests':r'case:yes','go_method_on_type':r'"func \\\\','or_terms':r'^\(\w+ or \w+\)'}
for f in folds:
    tr=L(f'data/train/{f}/train.jsonl');va=L(f'data/train/{f}/valid.jsonl')
    g=lambda R:[r['messages'][-1]['content'] for r in R]
    n=lambda R:[r['messages'][1]['content'] for r in R]
    ks=collections.Counter(q2kind[x] for x in g(tr));kv=collections.Counter(q2kind[x] for x in g(va))
    hid=f[5:]
    t_over=len({x.lower() for x in g(tr)}&heldq)+len({x.lower() for x in n(tr)}&heldn)
    v_test=len({x.lower() for x in g(va)}&testq)
    sig=sum(bool(re.search(SIG[hid],x)) for x in g(tr)+g(va)) if hid in SIG else '-'
    mm=m['train'][f]
    ok=ks[hid]==kv[hid]==0 and len(ks)==(10 if f=='all' else 9) and t_over==0 and v_test==0 and (len(tr),len(va),len(set(g(tr))),len(set(g(va))))==(mm['rows'],mm['valid_rows'],mm['queries'],mm['valid_queries'])
    sysm={r['messages'][0]['content'] for r in tr+va}
    say(f,ok,f"rows {len(tr)}/{len(va)} queries {len(set(g(tr)))} hiddenK in train {ks[hid]} valid {kv[hid]} own-syntax rows {sig} overlap {t_over}/{v_test} systemprompts {len(sysm)} roles3 {all(len(r['messages'])==3 for r in tr)}")
al={r['messages'][-1]['content'] for r in L('data/train/all/train.jsonl')}
c=collections.Counter(q2kind[x] for x in {r['query'] for r in items if r['split']=='train'}-al);tot=collections.Counter(r['kind'] for r in items if r['split']=='train')
print('  share removed from all, by kind',{k:round(c[k]/tot[k],3) for k in K})
print('--- recipe')
base=None
for f in folds:
    y=J(f'raw/small/{f}/lora.yaml');d=y.pop('data');a=y.pop('adapter_path')
    base=base or y
    t=J(f'raw/small/{f}/train.json');p=J(f'raw/small/{f}/predict.json')
    log=re.sub(r'\x1b\[[0-9;]*m','',open(f'{P}/raw/small/{f}/train.log').read())
    tl=[float(x) for x in re.findall(r'^\s+\d+\s+(\d+\.\d+) [▼▲]?',log,re.M)];vl=[float(x) for x in re.findall(r'val (\d+\.\d+)',log)]
    ada=sha(f'adapters/{f}/adapters.safetensors')
    ok=y==base and d.endswith('/train/'+f) and a.endswith('/adapters/'+f) and t['fold']==f and t['seed']==6 and t['iters']==500 and ada==t['adapter_sha256'] and f'/data/train/{f}' in re.sub(r'[\s│]','',log) and 'nan' not in log.lower()
    say(f,ok,f"sec {t['seconds']} fin {t['finished'][11:19]} train loss {tl[0]}->{tl[-1]} max after 100: {max(tl[4:]):.3f} n{len(tl)} val {vl} pred {p['seconds']}s {p['dtype']} b{p['batch']} {ada[:8]}")
say('11 different adapters',len({J(f'raw/small/{f}/train.json')['adapter_sha256'] for f in folds})==11)
print('  model revisions',{J(f'raw/small/{f}/train.json')['model_revision'] for f in folds},'versions',len({json.dumps([J(f'raw/small/{f}/train.json')['versions'],J(f'raw/small/{f}/predict.json')['versions']]) for f in folds}))
print('--- answers')
S={}
for f in folds:
    for part,ref in(('test',test),('valid',valid)):
        R=L(f'raw/small/{f}/{part}.jsonl');S[f,part]=R
        same=[r['rid'] for r in R]==[r['rid'] for r in ref] and all(a['gold']==b['gold'] and a['kind']==b['kind'] for a,b in zip(R,ref))
        ln=all(len(r['tokens'])==len(r['logprobs']) for r in R);neg=all(max(r['logprobs'],default=0)<=1e-6 for r in R)
        bt=[r['batch'] for r in R]==[i//32 for i in range(len(R))]
        cut=[r['rid'] for r in R if r['stop'] is None]
        say(f'{f}/{part}',same and ln and neg and bt,f"n {len(R)} empty {sum(not r['pred'] for r in R)} cut {len(cut)} newline {sum(r['stop']=='newline' for r in R)} tokens>=96 {sum(len(r['tokens'])>=96 for r in R)} sumsec {sum({r['batch']:r['batch_sec'] for r in R}.values()):.0f} sha {sha(f'raw/small/{f}/{part}.jsonl')[:8]}")
br=J('data/big_requests.json');B={}
tk={r['rid']:r for r in test}
for k in K:
    f='hide_'+k;R=L(f'raw/big/{f}/test.jsonl');B[f]=R
    sh=J(f'raw/big/{f}/predict.json')['shots']
    kc=collections.Counter(r['kind'] for r in R)
    allK={r['rid'] for r in test if r['kind']==k}
    qn={x:len({r['id'] for r in R if r['kind']==x}) for x in K if x!=k}
    ok={r['rid'] for r in R}==set(br[f]) and len(R)==len(br[f])==m['big_requests'][f] and allK<={r['rid'] for r in R} and len(sh)==9 and k not in{byid[s]['kind'] for s in sh} and set(qn.values())=={15}
    print(('OK   ' if ok else 'FAIL ')+'big '+f,len(R),'K',kc[k],'shot splits',{byid[s]['split'] for s in sh},'order=file',[r['rid'] for r in R]==br[f], 'cut',sum(r['stop'] is None for r in R),'empty',sum(not r['pred'] for r in R))
print('big total',sum(map(len,B.values())),'small total',sum(len(v) for v in S.values()))
print('--- do models differ (test): share of requests with identical tokens / identical token+logprob rows')
mn=1;mx=0;lpmax=0
for a,b in itertools.combinations(folds,2):
    A,Bb=S[a,'test'],S[b,'test'];s=sum(x['tokens']==y['tokens'] for x,y in zip(A,Bb))/949;l=sum(x['logprobs']==y['logprobs'] for x,y in zip(A,Bb))
    mn=min(mn,s);mx=max(mx,s);lpmax=max(lpmax,l)
print(f'  same tokens {mn:.3f}..{mx:.3f}; rows with fully equal logprobs, most in any pair: {lpmax}')
for a,b in itertools.combinations(K,2):
    x={r['rid']:r['logprobs'] for r in B['hide_'+a]};y={r['rid']:r['logprobs'] for r in B['hide_'+b]}
    c=set(x)&set(y);e=sum(x[i]==y[i] for i in c)
    if e: print('  big equal logprobs',a,b,e,len(c))
print('--- saved min-logprob field?',[k for k in S['all','test'][0]])
E={(r['rid']):r for r in S['all','test']}
Rr=L('raw/repeat/all.jsonl')
st=sum(r['tokens']==E[r['rid']]['tokens'] for r in Rr);d=[abs(min(r['logprobs'])-min(E[r['rid']]['logprobs'])) for r in Rr if r['tokens']==E[r['rid']]['tokens']]
dd=max(abs(x-y) for r in Rr for x,y in zip(r['logprobs'],E[r['rid']]['logprobs']))
print('G2 same tokens',st,'of',len(Rr),'max min-lp diff',max(d),'max any lp diff',dd,'kinds',collections.Counter(r['kind'] for r in Rr),'rows are first 64:',[r['rid'] for r in Rr]==[r['rid'] for r in test[:64]],'batch_sec differ',sum(r['batch_sec']!=E[r['rid']]['batch_sec'] for r in Rr))
Z=L('raw/search.jsonl');by={r['query']:r for r in Z}
allq={r['query'] for r in items}|{r['pred'] for v in S.values() for r in v}|{r['pred'] for v in B.values() for r in v}
say('search covers',set(by)==allq,f"{len(Z)} rows {len(by)} unique; needed {len(allq)}; missing {len(allq-set(by))} extra {len(set(by)-allq)}")
print('G5 unstable',sum(not r['stable'] for r in Z),'incomplete',sum(r['incomplete'] for r in Z),'status',collections.Counter(r['status'] for r in Z),'gold with 0 files',sum(by[r['query']]['n_files']==0 for r in items),'gold test 0 files',sum(by[r['gold']]['n_files']==0 for r in test))
print('empty key with files>0',sum((r['files_key']==hashlib.sha1(b'').hexdigest())!=(r['n_files']==0) for r in Z if r['status']=='ok'))
