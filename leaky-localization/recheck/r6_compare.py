"""Step 4: every estimate in results/results.json against own numbers from raw. Writes compare.tsv"""
import json, collections, sys
from lib import *
from mystats import *
T = json.load(open(f'{ROOT}/results/results.json'))
rows = []
def add(st, key, mine, theirs, tol=6e-5):
    if mine is None and theirs is None: return
    if theirs is None or mine is None: rows.append((st, key, mine, theirs, 'MISSING')); return
    rows.append((st, key, mine, theirs, 'ok' if abs(mine-theirs) <= tol else 'DIFF'))
def H(gr, k):   # from gold_rank dict
    r = [x for x in gr.values()]; ok = [x for x in r if x]
    return (float(all(x and x <= 5 for x in r)), float(any(x and x <= 5 for x in r)), 1/min(ok) if ok else 0.)[k]
def fuse(a, b, gold):
    sc = collections.defaultdict(float)
    for L in (a, b):
        for i, p in enumerate(L[:100], 1): sc[p] += 1/(60+i)
    o = sorted(sc, key=lambda p: (-round(sc[p], 14), p.encode('utf8', 'surrogateescape'))); pos = {p: i for i, p in enumerate(o, 1)}
    return {g: pos.get(g) for g in gold}
for st in ('loc', 'verified', 'gots'):
    F = {r['id']: r for r in jl(f'raw/{st}/facts.jsonl')}; ids = sorted(F); B = {r['id']: r['res'] for r in jl(f'raw/{st}/bm25.jsonl')}
    D = {r['id']: r['res'] for r in jl(f'raw/{st}/dense.jsonl')} if st != 'loc' else {}
    G = collections.defaultdict(dict)
    for i in ids:
        for src in ([B] + ([D] if D else [])):
            for k, v in src[i].items(): G[k][i] = v['gold_rank']
        if D:
            for c in ('orig', 'name_deleted', 'frame_deleted'): G['hybrid|'+c][i] = fuse(B[i]['bm25|'+c]['top'], D[i]['dense|'+c]['top'], F[i]['gold'])
    def check(key, sys_, m, keep, X):
        N = [i for i in ids if F[i]['named'] and keep(F[i])]; O = [i for i in ids if not F[i]['named'] and keep(F[i])]; cN = [F[i]['repo'] for i in N]; cO = [F[i]['repo'] for i in O]
        h = lambda c, I: [H(G[f'{sys_}|{c}'][i], m) for i in I]
        a, d, o = h('orig', N), h('name_deleted', N), h('orig', O)
        add(st, key+'/n_named', len(N), X['n_named']); add(st, key+'/n_other', len(O), X['n_other']); add(st, key+'/repos', len(set(cN+cO)), X['repos'])
        for nm, v in (('all', a+o), ('named', a), ('other', o), ('named_deleted', d)): add(st, key+'/'+nm, float(np.mean(v)), X[nm])
        gap = two_group(a, cN, o, cO); eff = mean_cr2([x-y for x, y in zip(a, d)], cN); rest = two_group(d, cN, o, cO)
        for nm, r in (('gap', gap), ('effect', eff), ('rest', rest)):
            x = X[nm]; add(st, f'{key}/{nm}/est', r['est'], x['est']); add(st, f'{key}/{nm}/cr2_lo', r['lo'], x['cr2_ci'][0], 1.1e-4); add(st, f'{key}/{nm}/cr2_hi', r['hi'], x['cr2_ci'][1], 1.1e-4); add(st, f'{key}/{nm}/df', r['df'], x['cr2_df'], 1e-3)
            if r['p'] is not None and x['cr2_p'] is not None and r['se'] > 1e-9: add(st, f'{key}/{nm}/p', r['p'], x['cr2_p'], 1e-6)
        if m < 2: add(st, key+'/lost', sum(x > y for x, y in zip(a, d)), X['lost']); add(st, key+'/gained', sum(x < y for x, y in zip(a, d)), X['gained'])
        al = float(np.mean(a+o)); add(st, key+'/score_drop_if_filtered', al-float(np.mean(o)), X['score_drop_if_filtered']); add(st, key+'/score_drop_if_deleted', al-float(np.mean(d+o)), X['score_drop_if_deleted'])
        if X.get('rest_within_repo'):
            w = within(d, cN, o, cO); x = X['rest_within_repo']; add(st, key+'/within/est', w['est'], x['est']); add(st, key+'/within/lo', w['lo'], x['cr2_ci'][0], 1.1e-4); add(st, key+'/within/hi', w['hi'], x['cr2_ci'][1], 1.1e-4); add(st, key+'/within/df', w['df'], x['cr2_df'], 1e-3); add(st, key+'/repo_mix', rest['est']-w['est'], X['repo_mix_part'], 1.1e-4)
        if X.get('rest_frame_deleted'):
            f1, f0 = h('frame_deleted', N), h('frame_deleted', O); r = two_group(f1, cN, f0, cO); x = X['rest_frame_deleted']
            for nm, v, t in (('named', float(np.mean(f1)), x['named']), ('other', float(np.mean(f0)), x['other']), ('est', r['est'], x['est']), ('lo', r['lo'], x['cr2_ci'][0]), ('hi', r['hi'], x['cr2_ci'][1]), ('minus', rest['est']-r['est'], x['rest_minus_this'])): add(st, f'{key}/rest_frame/{nm}', v, t, 1.1e-4)
        if X.get('equal_weight_per_repo'):
            e = equal_weight(d, cN, o, cO); x = X['equal_weight_per_repo']; add(st, key+'/equal/n', e['n'], x['repos']); add(st, key+'/equal/est', e['est'], x['rest']['est']); add(st, key+'/equal/lo', e['lo'], x['rest']['t_ci'][0], 1.1e-4); add(st, key+'/equal/hi', e['hi'], x['rest']['t_ci'][1], 1.1e-4)
            e = equal_weight(a, cN, o, cO); add(st, key+'/equal/gap', e['est'], x['gap']['est'])
        rb = boot_repo(d, cN, o, cO, 10000); ib = boot_issue(d, o, 10000)
        for nm, v, t in (('repo_boot_lo', rb[0], X['rest']['repo_ci'][0]), ('repo_boot_hi', rb[1], X['rest']['repo_ci'][1]), ('issue_boot_lo', ib[0], X['rest']['issue_ci'][0]), ('issue_boot_hi', ib[1], X['rest']['issue_ci'][1])): add(st, f'{key}/rest/{nm}', v, t, .012)
    X = T['sets'][st]; yes = lambda f: True; S = dict(X['secondary'])
    add(st, 'named', sum(F[i]['named'] for i in ids), X['named']); add(st, 'other', sum(not F[i]['named'] for i in ids), X['other'])
    keeps = {'one_gold_file': lambda f: len(f['gold']) == 1, 'name_points_to_one_file': lambda f: not f['named'] or f['unique_pointer'], 'no_stem_or_gold_symbol_left': lambda f: not f['stem_left'] and not f['symbols_left'],
             'no_module_path_left': lambda f: not f['module_left'], 'no_gold_line_left': lambda f: f['gold_line_left'] == 0, 'no_traceback': lambda f: not f['has_traceback'], 'without_init_only': lambda f: not f['named'] or not all(g.endswith('__init__.py') for g in f['gold_mentions']),
             'bug_reports_only': lambda f: f['category'] == 'Bug Report', 'without_repos_in_verified': lambda f: not f['repo_in_verified']}
    for s, x in X['main'].items(): check(s, s, 0, yes, x)
    for k in list(S):
        x = S[k]; s = k.split('_')[0]
        if k in ('bm25_path10', 'bm25_path40', 'bm25_binary'): check(k, k, 0, yes, x)
        elif k.endswith('any_gold_in_top5'): check(k, s, 1, yes, x)
        elif k.endswith('reciprocal_rank'): check(k, s, 2, yes, x)
        elif k[len(s)+1:] in keeps: check(k, s, 0, keeps[k[len(s)+1:]], x)
        elif k.endswith('leave_one_repo_out'):
            for r, v in x.items():
                N = [i for i in ids if F[i]['named'] and F[i]['repo'] != r]; O = [i for i in ids if not F[i]['named'] and F[i]['repo'] != r]
                a, d, o = (float(np.mean([H(G[f'{s}|{c}'][i], 0) for i in I])) for c, I in (('orig', N), ('name_deleted', N), ('orig', O)))
                for nm, m, t in (('gap', a-o, v[0]), ('effect', a-d, v[1]), ('rest', d-o, v[2])): add(st, f'{k}/{r}/{nm}', m, t)
        elif k.endswith('name_and_symbols'):
            z = lambda c, w: float(np.mean([H(G[f'{s}|{c}'][i], 0) for i in ids if F[i]['named'] == w]))
            n, o = z('name_symbols_deleted', True), z('name_symbols_deleted', False)
            for nm, m in (('named', n), ('other', o), ('drop_named', z('orig', True)-n), ('drop_other', z('orig', False)-o), ('gap_after', n-o)): add(st, f'{k}/{nm}', m, x[nm])
        elif '_vs_' in k and 'lines' not in k:
            c = k.split('_vs_')[1]; I = [i for i in ids if i in G[f'{s}|{c}_s1']]; h = lambda c, i: H(G[f'{s}|{c}'][i], 0)
            dn = [h('orig', i)-h('name_deleted', i) for i in I]; dc = [h('orig', i)-np.mean([h(f'{c}_s{j}', i) for j in range(1, 6)]) for i in I]; cl = [F[i]['repo'] for i in I]
            add(st, k+'/issues', len(I), x['issues'])
            for nm, v in (('drop_name', dn), ('drop_control', dc), ('name_minus_control', [p-q for p, q in zip(dn, dc)])):
                b = boot_repo_mean(v, cl, 10000); add(st, f'{k}/{nm}', float(np.mean(v)), x[nm][0]); add(st, f'{k}/{nm}/boot_lo', b[0], x[nm][1][0], .012); add(st, f'{k}/{nm}/boot_hi', b[1], x[nm][1][1], .012)
        elif k.endswith('frame_lines_vs_other_lines'):
            for w, y in x.items():
                I = [i for i in ids if i in G[f'{s}|other_lines_deleted_s1'] and F[i]['named'] == (w == 'named')]; h = lambda c, i: H(G[f'{s}|{c}'][i], 0)
                add(st, f'{k}/{w}/issues', len(I), y['issues']); b = np.mean([h('name_deleted', i) for i in I]); add(st, f'{k}/{w}/frame', float(b-np.mean([h('frame_deleted', i) for i in I])), y['drop_frame_lines']); add(st, f'{k}/{w}/ctl', float(b-np.mean([h(f'other_lines_deleted_s{j}', i) for i in I for j in range(1, 6)])), y['drop_other_lines'])
        elif k == 'name_matcher':
            for nm, w in (('named', True), ('other', False)):
                for c in ('orig', 'name_deleted'):
                    for m, t in ((0, 'acc5'), (1, 'any5')): add(st, f'{k}/{nm}_{c}_{t}', float(np.mean([H(G[f'name_matcher|{c}'][i], m) for i in ids if F[i]['named'] == w])), x[f'{nm}_{c}_{t}'])
        else: print('not compared:', st, k)
with open(f'{ROOT}/recheck/compare.tsv', 'w') as f:
    f.write('set\tquantity\tmine\ttheirs\tstatus\n')
    for r in rows: f.write('\t'.join(str(round(x, 5)) if isinstance(x, float) else str(x) for x in r)+'\n')
print(collections.Counter(r[4] for r in rows)); [print(r) for r in rows if r[4] != 'ok']
P = T['primary']; print({k: (v if not isinstance(v, (dict, list)) else v) for k, v in P.items()})
