import sys, json, collections
from lib import *
from mystats import *
st = sys.argv[1]
F = {r['id']: r for r in jl(f'raw/{st}/facts.jsonl')}; ids = sorted(F)
R = {s: {} for s in ('bm25', 'dense')}
prob = collections.Counter()
for s in R:
    if not os.path.exists(f'{ROOT}/raw/{st}/{s}.jsonl'): continue
    for r in jl(f'raw/{st}/{s}.jsonl'):
        assert r['id'] not in R[s], 'dup'; R[s][r['id']] = r['res']
        assert r['repo'] == F[r['id']]['repo'] and r['commit'] == F[r['id']]['commit']
    assert set(R[s]) == set(F)
def acc(top, gold, k=5): return float(set(gold) <= set(top[:k]))
def anyk(top, gold, k=5): return float(bool(set(gold) & set(top[:k])))
def rr(top, gold):
    q = [i for i, p in enumerate(top, 1) if p in gold]; return 1/q[0] if q else 0.
def fuse(a, b, rev=False):
    sc = collections.defaultdict(float)
    for L in (a, b):
        for i, p in enumerate(L[:100], 1): sc[p] += 1/(60+i)
    ps = sorted(sc, key=lambda p: p.encode('utf8', 'surrogateescape'), reverse=rev)
    return sorted(ps, key=lambda p: -round(sc[p], 14))
# integrity
for s in R:
    for i, res in R[s].items():
        g = F[i]['gold']
        for k, v in res.items():
            if len(set(v['top'])) != len(v['top']): prob[s+' dup in top'] += 1
            if any(a < b for a, b in zip(v['score'], v['score'][1:])): prob[s+' scores not sorted'] += 1
            if set(v['gold_rank']) != set(g): prob[s+' gold_rank keys'] += 1
            for p, q in v['gold_rank'].items():
                pos = v['top'].index(p)+1 if p in v['top'] else None
                if (pos is not None and pos != q) or (pos is None and q is not None and q <= len(v['top'])): prob[s+' gold_rank mismatch '+k.split('|')[0]] += 1
            if not F[i]['named'] and k.endswith('|name_deleted') and res[k.split('|')[0]+'|orig']['top'] != v['top']: prob['other changed by name_deleted'] += 1
systems = {}
for v in ('bm25', 'bm25_path10', 'bm25_path40', 'bm25_binary', 'name_matcher'):
    systems[v] = {c: {i: R['bm25'][i][f'{v}|{c}']['top'] for i in ids} for c in ('orig', 'name_deleted', 'frame_deleted') if all(f'{v}|{c}' in R['bm25'][i] for i in ids)}
if R['dense']:
    systems['dense'] = {c: {i: R['dense'][i]['dense|'+c]['top'] for i in ids} for c in ('orig', 'name_deleted', 'frame_deleted')}
    for nm, rev in (('hybrid', False), ('hybrid_reverse_ties', True)):
        systems[nm] = {c: {i: fuse(systems['bm25'][c][i], systems['dense'][c][i], rev) for i in ids} for c in ('orig', 'name_deleted', 'frame_deleted')}
N = [i for i in ids if F[i]['named']]; O = [i for i in ids if not F[i]['named']]
cN = [F[i]['repo'] for i in N]; cO = [F[i]['repo'] for i in O]
out = {'set': st, 'named': len(N), 'other': len(O), 'repos': len(set(cN) | set(cO)), 'repos_both': len(set(cN) & set(cO)), 'integrity_problems': dict(prob), 'systems': {}}
full = {'bm25', 'dense', 'hybrid'}
for s, C in systems.items():
    for mname, mf in (('acc5', acc), ('any5', anyk), ('rr', rr)):
        if mname != 'acc5' and s not in full: continue
        Y = {c: {i: mf(C[c][i], F[i]['gold']) for i in ids} for c in C}
        A = {c: ([Y[c][i] for i in N], [Y[c][i] for i in O]) for c in C}
        o = {'acc': {c: [float(np.mean(a)), float(np.mean(b)), float(np.mean(a+b))] for c, (a, b) in A.items()}}
        o['gap'] = two_group(A['orig'][0], cN, A['orig'][1], cO)
        o['effect'] = mean_cr2([a-b for a, b in zip(A['orig'][0], A['name_deleted'][0])], cN)
        o['rest'] = two_group(A['name_deleted'][0], cN, A['orig'][1], cO)
        o['lost'] = sum(a > b for a, b in zip(A['orig'][0], A['name_deleted'][0])); o['gained'] = sum(a < b for a, b in zip(A['orig'][0], A['name_deleted'][0]))
        if 'frame_deleted' in A:
            o['rest_frame'] = two_group(A['frame_deleted'][0], cN, A['frame_deleted'][1], cO)
            for z, (tag, idx) in enumerate((('named', cN), ('other', cO))):
                o['frame_drop_beyond_name_'+tag] = mean_cr2([a-b for a, b in zip(A['name_deleted'][z], A['frame_deleted'][z])], idx)
        o['rest_issue_boot'] = boot_issue(A['name_deleted'][0], A['orig'][1])
        o['rest_repo_boot'] = boot_repo(A['name_deleted'][0], cN, A['orig'][1], cO)
        o['rest_within'] = within(A['name_deleted'][0], cN, A['orig'][1], cO)
        o['rest_equal'] = equal_weight(A['name_deleted'][0], cN, A['orig'][1], cO)
        out['systems'][s+'/'+mname] = o
# controls
out['controls'] = {}
for s in ('bm25', 'dense'):
    if not R[s]: continue
    h = lambda i, c: acc(R[s][i][f'{s}|{c}']['top'], F[i]['gold'])
    for ctl in ('other_name_deleted', 'random_words_deleted'):
        I = [i for i in ids if f'{s}|{ctl}_s1' in R[s][i]]; assert all(F[i]['named'] for i in I)
        og = [h(i, 'orig') for i in I]; nd = [h(i, 'name_deleted') for i in I]; cd = [np.mean([h(i, f'{ctl}_s{k}') for k in range(1, 6)]) for i in I]; cc = [F[i]['repo'] for i in I]
        d = [b-a for a, b in zip(nd, cd)]
        out['controls'][f'{s}/{ctl}'] = dict(n=len(I), orig=float(np.mean(og)), name_deleted=float(np.mean(nd)), control=float(np.mean(cd)), drop_name=float(np.mean(og)-np.mean(nd)), drop_control=float(np.mean(og)-np.mean(cd)), diff=float(np.mean(d)), repo_boot=boot_repo_mean(d, cc), cr2=mean_cr2(d, cc))
    for tag in ('named', 'other'):
        I = [i for i in ids if f'{s}|other_lines_deleted_s1' in R[s][i] and F[i]['named'] == (tag == 'named')]
        assert all(F[i]['lines_control_ok'] for i in I)
        nd = [h(i, 'name_deleted') for i in I]; fd = [h(i, 'frame_deleted') for i in I]; cd = [np.mean([h(i, f'other_lines_deleted_s{k}') for k in range(1, 6)]) for i in I]; cc = [F[i]['repo'] for i in I]
        d = [b-a for a, b in zip(fd, cd)]
        out['controls'][f'{s}/lines/{tag}'] = dict(n=len(I), name_deleted=float(np.mean(nd)), frame_deleted=float(np.mean(fd)), control=float(np.mean(cd)), drop_frame=float(np.mean(nd)-np.mean(fd)), drop_control=float(np.mean(nd)-np.mean(cd)), diff=float(np.mean(d)), repo_boot=boot_repo_mean(d, cc), cr2=mean_cr2(d, cc))
json.dump(out, open(f'{ROOT}/recheck/mine_{st}.json', 'w'), indent=1)
def ci(x): return '%.4f [%.4f, %.4f]%s%s' % (x['est'], x['lo'], x['hi'], ' df %.2f' % x['df'] if 'df' in x else ' n %d' % x['n'], ' p %.4f' % x['p'] if x.get('p') is not None else '')
print('=====', st, {k: out[k] for k in ('named', 'other', 'repos', 'repos_both', 'integrity_problems')})
for s, o in out['systems'].items():
    print('--', s, {c: [round(q, 4) for q in v] for c, v in o['acc'].items()}, 'lost', o['lost'], 'gained', o['gained'])
    for k in ('gap', 'effect', 'rest', 'rest_frame', 'rest_within', 'rest_equal', 'frame_drop_beyond_name_named', 'frame_drop_beyond_name_other'):
        if k in o: print('   ', k, ci(o[k]))
    print('    issue boot', np.round(o['rest_issue_boot'], 4), 'repo boot', np.round(o['rest_repo_boot'], 4))
for k, v in out['controls'].items(): print('ctl', k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items() if a not in ('cr2', 'repo_boot')}, 'boot', np.round(v['repo_boot'], 4), 'cr2', ci(v['cr2']))
