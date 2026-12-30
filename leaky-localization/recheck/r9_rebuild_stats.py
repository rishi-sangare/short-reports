import sys, glob
from lib import *
from mystats import *
for st in ('loc', 'verified'):
    F = {r['id']: r for r in jl(f'raw/{st}/facts.jsonl')}; R = {r['id']: r['res'] for r in jl(f'raw/{st}/bm25.jsonl')}; M = {}
    for f in glob.glob(f'{ROOT}/recheck/bm25_{st}_?.jsonl'):
        for r in jl(os.path.relpath(f, ROOT)): M[r['id']] = r
    assert set(M) == set(F); C = ('orig', 'name_deleted', 'frame_deleted')
    print(st, 'issues', len(M), 'rule A: top 100 identical', {c: sum(m['same100_'+c] for m in M.values()) for c in C}, 'top5 identical', {c: sum(m['top']['A|'+c] == R[i]['bm25|'+c]['top'][:5] for i, m in M.items()) for c in C}, 'largest score difference', max(m['maxdiff_'+c] for m in M.values() for c in C))
    N = [i for i in F if F[i]['named']]; O = [i for i in F if not F[i]['named']]; cN = [F[i]['repo'] for i in N]; cO = [F[i]['repo'] for i in O]
    for v in 'AB':
        h = lambda c, I: [float(set(F[i]['gold']) <= set(M[i]['top'][f'{v}|{c}'])) for i in I]
        a, d, o, f1, f0 = h('orig', N), h('name_deleted', N), h('orig', O), h('frame_deleted', N), h('frame_deleted', O)
        s = lambda r: '%.4f [%.4f, %.4f]' % (r['est'], r['lo'], r['hi'])
        print('  rule', v, 'named %.4f other %.4f deleted %.4f frame %.4f/%.4f' % tuple(map(np.mean, (a, o, d, f1, f0))), 'gap', s(two_group(a, cN, o, cO)), 'effect', s(mean_cr2([x-y for x, y in zip(a, d)], cN)), 'rest', s(two_group(d, cN, o, cO)), 'rest frame', s(two_group(f1, cN, f0, cO)), 'issue hits changed vs raw', sum(float(set(F[i]['gold']) <= set(M[i]['top'][v+'|orig'])) != float(set(F[i]['gold']) <= set(R[i]['bm25|orig']['top'][:5])) for i in F))
