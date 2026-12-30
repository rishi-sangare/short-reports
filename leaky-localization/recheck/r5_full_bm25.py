"""Full BM25 rebuild from git objects for every issue of a set, two token rules:
 A = parts are added only when the identifier has 2 or more parts (what src does); B = PROTOCOL wording read literally (part added whenever it differs from the whole).
usage: r5_full_bm25.py set part nparts"""
import sys, math, collections, time, json
from lib import *
st, part, nparts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
items = jl(f'data/{st}/items.jsonl'); raw = {r['id']: r['res'] for r in jl(f'raw/{st}/bm25.jsonl')}
by = collections.defaultdict(list)
for x in items: by[x['repo']].append(x)
order = sorted(by, key=lambda r: -sum(x['n_files'] for x in by[r])); load = [0]*nparts; mine = []
for r in order:
    k = load.index(min(load)); load[k] += sum(x['n_files'] for x in by[r])
    if k == part: mine.append(r)
ID = re.compile(r'[A-Za-z_][A-Za-z0-9_]*'); PARTS = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+')
memo = {}
def expand(w):
    if w in memo: return memo[w]
    lw = sys.intern(w.lower()); ps = [sys.intern(p.lower()) for p in PARTS.findall(w)]
    A = [lw] + ([p for p in ps if len(p) > 1] if len(ps) > 1 else [])
    B = [lw] + [p for p in ps if len(p) > 1 and p != lw]
    memo[w] = (tuple(A), tuple(B)); return memo[w]
def count(t):
    c = collections.Counter(ID.findall(t)); a = collections.Counter(); b = collections.Counter()
    for w, m in c.items():
        A, B = expand(w)
        for z in A: a[z] += m
        for z in B: b[z] += m
    return a, b
def blobs(d, shas):
    if not shas: return {}
    out = git(d, 'cat-file', '--batch', inp=('\n'.join(shas)+'\n').encode()); res = {}; k = 0
    for s in shas:
        e = out.index(b'\n', k); sz = int(out[k:e].split()[2]); res[s] = out[e+1:e+1+sz].decode('utf8', 'replace'); k = e+2+sz
    return res
out = open(f'{ROOT}/recheck/bm25_{st}_{part}.jsonl', 'w'); t0 = time.time(); n = 0
for repo in mine:
    memo.clear(); d = repo_dir(st, repo); BC = {}; PC = {}; trees = {}
    for x in by[repo]:
        c = x['commit']
        if c not in trees: trees[c] = [(p, s) for p, s, m in ls_tree(d, c) if m != '120000' and searched(repo, p)]
        fs = trees[c]; need = sorted({s for _, s in fs} - set(BC))
        for s, t in blobs(d, need).items(): BC[s] = count(t)
        for p, _ in fs:
            if p not in PC: PC[p] = count(p)
        rec = {'id': x['id'], 'top': {}}
        for v in (0, 1):
            L = [sum(BC[s][v].values())+sum(PC[p][v].values()) for p, s in fs]; av = sum(L)/len(L); N = len(fs); nm = [1.2*(.25+.75*l/av) for l in L]
            cache = {}
            for cond in ('orig', 'name_deleted', 'frame_deleted'):
                q = count(x['cond'][cond])[v]; sc = [0.]*N
                for w, m in q.items():
                    if w not in cache:
                        h = []
                        for j, (p, s) in enumerate(fs):
                            tf = BC[s][v].get(w, 0)+PC[p][v].get(w, 0)
                            if tf: h.append((j, tf*2.2/(tf+nm[j])))
                        idf = math.log(1+(N-len(h)+.5)/(len(h)+.5)); cache[w] = [(j, idf*z) for j, z in h]
                    for j, z in cache[w]: sc[j] += m*z
                o = sorted(range(N), key=lambda j: (-round(sc[j], 9), fs[j][0].encode('utf8', 'surrogateescape')))[:100]
                top = [fs[j][0] for j in o if sc[j] > 0]; rec['top']['AB'[v]+'|'+cond] = top[:5]
                if v == 0:
                    r = raw[x['id']]['bm25|'+cond]; rec['same100_'+cond] = top == r['top']; rec['maxdiff_'+cond] = max([abs(sc[j]-s) for j, s in zip(o, r['score'])], default=0)
        out.write(json.dumps(rec)+'\n'); out.flush(); n += 1
print(st, part, n, 'issues', '%.0fs' % (time.time()-t0))
