"""BM25 from the git objects, own tokeniser written from PROTOCOL section 5. usage: r3_bm25.py part nparts [n]"""
import sys, random, math, collections, time
from lib import *
part, nparts = int(sys.argv[1]), int(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 15
items = {r['id']: r for r in jl('data/loc/items.jsonl')}; raw = {r['id']: r['res'] for r in jl('raw/loc/bm25.jsonl')}
ids = sorted(items); pick = random.Random(4242).sample(ids, n)[part::nparts]
ID = re.compile(r'[A-Za-z_][A-Za-z0-9_]*'); PARTS = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+')
def toks(t):
    out = []
    for w in ID.findall(t):
        lw = w.lower(); out.append(lw)
        ps = [p.lower() for q in w.split('_') for p in PARTS.findall(q)]
        out += [p for p in ps if len(p) >= 2 and p != lw]
    return out
def blobs(d, shas):
    out = git(d, 'cat-file', '--batch', inp=('\n'.join(shas)+'\n').encode()); res = []; k = 0
    while k < len(out):
        e = out.index(b'\n', k); sz = int(out[k:e].split()[2]); res.append(out[e+1:e+1+sz]); k = e+2+sz
    return res
for i in pick:
    t0 = time.time(); x = items[i]; d = repo_dir('loc', x['repo'])
    fs = [(p, s) for p, s, m in ls_tree(d, x['commit']) if searched(x['repo'], p) and m != '120000']
    bl = blobs(d, [s for _, s in fs]); docs = [collections.Counter(toks(p+'\n'+b.decode('utf8', 'replace'))) for (p, _), b in zip(fs, bl)]
    L = [sum(c.values()) for c in docs]; av = sum(L)/len(L); N = len(docs); df = collections.Counter(w for c in docs for w in c)
    for c in ('orig', 'name_deleted', 'frame_deleted'):
        q = collections.Counter(toks(x['cond'][c])); sc = []
        for (p, _), D, l in zip(fs, docs, L):
            s = 0.
            for w, m in q.items():
                tf = D.get(w, 0)
                if tf: s += m*math.log(1+(N-df[w]+.5)/(df[w]+.5))*tf*2.2/(tf+1.2*(1-.75+.75*l/av))
            sc.append((-s, p.encode('utf8', 'surrogateescape'), p))
        sc.sort(); mine = [p for _, _, p in sc[:5]]; r = raw[i]['bm25|'+c]
        print(i, 'named' if x['named'] else 'other', c, 'N', N, 'top5 same', mine == r['top'][:len(mine)], 'set same', set(mine) == set(r['top'][:5]), 'my scores', [round(-s, 3) for s, _, _ in sc[:3]], 'raw', [round(s, 3) for s in r['score'][:3]], 'top100 same', [p for _, _, p in sc[:100]] == r['top'], '%.0fs' % (time.time()-t0), flush=True)
