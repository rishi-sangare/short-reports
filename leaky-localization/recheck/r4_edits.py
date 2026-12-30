"""By-eye check plus an automatic check on all issues: what exactly was deleted"""
import sys, random, difflib, collections
from lib import *
st = sys.argv[1]; items = {r['id']: r for r in jl(f'data/{st}/items.jsonl')}
def edits(a, b):
    """walk: b must be a with spans replaced by a space (or removed). returns spans using difflib on tokens"""
    A = re.findall(r'\s+|\w+|[^\w\s]', a); B = re.findall(r'\s+|\w+|[^\w\s]', b)
    out = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op != 'equal': out.append((''.join(A[max(0, i-6):i]), ''.join(A[i:j]), ''.join(B[k:l]), ''.join(A[j:j+6])))
    return out
if len(sys.argv) > 2:
    N = sorted(i for i in items if items[i]['named'])
    for i in random.Random(99).sample(N, 15):
        x = items[i]; print('#####', i, x['gold'])
        for l, d, r, rr in edits(x['cond']['orig'], x['cond']['name_deleted'])[:7]: print('   ', repr(l), '<<', repr(d), '>> ->', repr(r), '|', repr(rr))
bad = collections.Counter(); ex = []
for i, x in items.items():
    o, n, f = (x['cond'][c] for c in ('orig', 'name_deleted', 'frame_deleted'))
    # rebuild from the stored spans
    y = o; 
    for a, b in sorted(x['spans'], reverse=True): y = y[:a]+' '+y[b:]
    if y != n: bad['spans do not rebuild name_deleted'] += 1; ex.append(('rebuild', i))
    if my_tag(n, x['gold'])[0]: bad['gold name still found by my rule after name deletion'] += 1; ex.append(('left', i, my_tag(n, x['gold'])[0][:2]))
    if my_tag(f, x['gold'])[0]: bad['gold name left in frame_deleted'] += 1; ex.append(('leftf', i, my_tag(f, x['gold'])[0][:2]))
    cut = [o[a:b] for a, b in x['spans']]
    for q in cut:
        if not any(g.split('/')[-1].lower() in q.lower() for g in x['gold']): bad['span without gold base name'] += 1; ex.append(('span', i, q))
        if '\n' in q or len(q) > 250: bad['span with newline or > 250 chars'] += 1; ex.append(('long', i, q[:300]))
        if re.search(r'\s', q): bad['span with blank'] += 1; ex.append(('blank', i, q[:300]))
    if not x['named'] and (n != o or x['spans']): bad['other changed'] += 1
print(st, dict(bad)); [print('  ', e) for e in ex[:30]]
