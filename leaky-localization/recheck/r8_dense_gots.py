"""gots tag and gold against the mined file; dense ranking of random issues rebuilt from the stored vectors with own code"""
import pickle, glob, random, hashlib
import numpy as np
from lib import *
L = {r['id']: r for r in jl('data/raw/gots/localization.jsonl')}; G = {r['id']: r for r in jl('data/gots/items.jsonl')}
print('gots ids same', set(L) == set(G), 'gold differs', [i for i in G if set(G[i]['gold']) != set(L[i]['gold'])], 'text differs', sum(G[i]['cond']['orig'] != L[i]['title']+'\n'+L[i]['body'] for i in G))
for i, x in G.items():
    h, a = my_tag(x['cond']['orig'], x['gold'])
    if bool(h) != x['named']: print('gots tag differs', i, 'mine', bool(h), 'theirs', x['named'], x['gold'], h[:3], a[:3], x['gold_mentions'][:3])
Q0 = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
sha = lambda s: hashlib.sha256(s.encode('utf-8', 'surrogatepass')).hexdigest()[:24]
for st in ('verified', 'gots'):
    v = f'{ROOT}/index/{st}/vec'; load = lambda k: (np.concatenate([np.load(f) for f in sorted(glob.glob(f'{v}/{k}_0*.npy'))]).astype(np.float64), {h: i for i, h in enumerate(json.load(open(f'{v}/{k}_order.json')))})
    C, ci = load('chunk'); Q, qi = load('query'); print(st, 'chunks', C.shape, 'queries', Q.shape, 'norms', np.linalg.norm(C, axis=1).min(), np.linalg.norm(C, axis=1).max())
    corp = pickle.load(open(f'{ROOT}/index/{st}/corpora.pkl', 'rb')); fc = pickle.load(open(f'{ROOT}/index/{st}/filechunks.pkl', 'rb')); I = {r['id']: r for r in jl(f'data/{st}/items.jsonl')}; R = {r['id']: r['res'] for r in jl(f'raw/{st}/dense.jsonl')}
    same = tot = 0
    for i in random.Random(5).sample(sorted(I), 25):
        x = I[i]
        for c in ('orig', 'name_deleted', 'frame_deleted'):
            q = Q[qi[sha(x['cond'][c])]]; q = q/np.linalg.norm(q); s = []
            for p, b in corp[i]:
                m = C[[ci[h] for h in fc[x['repo'], p, b]]]; s.append((-float((m@q/np.linalg.norm(m, axis=1)).max()), p))
            s.sort(); tot += 1; ok = [p for _, p in s[:5]] == R[i]['dense|'+c]['top'][:5]; same += ok
            if not ok: print('  differs', i, c, s[:6], R[i]['dense|'+c]['top'][:6])
    print(st, 'dense top 5 same', same, 'of', tot)
