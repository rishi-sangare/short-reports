import collections, sys
import pyarrow.parquet as pq
from lib import *
st = sys.argv[1]
f = {'loc': 'locbench', 'verified': 'verified'}[st]
rows = {r['instance_id']: r for r in pq.read_table(f'{ROOT}/data/raw/{f}.parquet').to_pylist()}
facts = {r['id']: r for r in jl(f'raw/{st}/facts.jsonl')}
items = {r['id']: r for r in jl(f'data/{st}/items.jsonl')}
assert set(facts) == set(items)
seen = {}; dup = []
for i, r in rows.items():
    k = r['problem_statement']
    if k in seen: dup.append((i, seen[k]))
    else: seen[k] = i
print(st, 'rows', len(rows), 'used', len(facts), 'dup text', dup, 'missing', sorted(set(rows) - set(facts)))
print('text differs from source:', [i for i in items if items[i]['cond']['orig'] != rows[i]['problem_statement']])
bad = {k: [] for k in ['repo', 'commit', 'gold', 'nfiles', 'tag', 'facts_vs_items', 'nogold']}
notes = []; tagc = collections.Counter(); newf = 0; nots = 0; multi = 0; iss_ns = set()
for i, r in rows.items():
    if i not in facts: continue
    x = facts[i]
    if x['repo'] != r['repo']: bad['repo'].append(i)
    if x['commit'] != r['base_commit']: bad['commit'].append(i)
    if any(items[i][k] != x[k] for k in ('gold', 'named', 'repo', 'commit')): bad['facts_vs_items'].append(i)
    tree = {p for p, _, m in ls_tree(repo_dir(st, r['repo']), r['base_commit']) if m != '120000'}
    S = {p for p in tree if searched(r['repo'], p)}
    if len(S) != x['n_files']: bad['nfiles'].append((i, len(S), x['n_files']))
    g = set()
    for h in patch_files(r['patch']):
        p = h['old']
        if p in S: g.add(p)
        elif p in tree: nots += 1; iss_ns.add(i)
        else: newf += 1; iss_ns.add(i)
    if not g: bad['nogold'].append(i)
    if g != set(x['gold']): bad['gold'].append((i, sorted(g), x['gold']))
    hits, amb = my_tag(r['problem_statement'], x['gold'])
    tagc[(bool(hits), x['named'])] += 1
    if bool(hits) != x['named']: bad['tag'].append((i, 'mine', bool(hits), 'theirs', x['named'], x['gold'], hits[:3], amb[:4], x['gold_mentions'][:3]))
    elif amb and not hits: notes.append((i, x['gold'], amb[:3]))
print('changed but not searched', nots, 'new', newf, 'issues', len(iss_ns))
print('tag (mine, theirs):', dict(tagc))
for k, v in bad.items():
    print('##', k, len(v)); [print('  ', q) for q in v[:40]]
print('## both say other, but gold base name letters present with other dirs:', len(notes)); [print('  ', q) for q in notes]
