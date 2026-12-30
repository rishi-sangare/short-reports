"""seed sensitivity of the bootstraps; size of control deletions; freeze hashes; query truncation"""
import hashlib
from lib import *
from mystats import *
F = {r['id']: r for r in jl('raw/loc/facts.jsonl')}; R = {r['id']: r['res'] for r in jl('raw/loc/bm25.jsonl')}
a = lambda i, c: float(set(F[i]['gold']) <= set(R[i]['bm25|'+c]['top'][:5]))
N = [i for i in F if F[i]['named']]; O = [i for i in F if not F[i]['named']]; cN = [F[i]['repo'] for i in N]; cO = [F[i]['repo'] for i in O]
d = [a(i, 'name_deleted') for i in N]; o = [a(i, 'orig') for i in O]
lows = [boot_repo(d, cN, o, cO, 10000, s)[0] for s in range(200)]
print('repo bootstrap rest, loc: lower end over 200 seeds of 10,000 draws: min %.4f median %.4f max %.4f; share above 0: %.2f' % (min(lows), np.median(lows), max(lows), np.mean(np.array(lows) > 0)))
print('one run of 400,000 draws', boot_repo(d, cN, o, cO, 400000, 5)); print('issue bootstrap 100,000', boot_issue(d, o, 100000, 5))
W = lambda t: len(re.findall(r'[A-Za-z_]\w*', t))
for st in ('loc', 'verified', 'gots'):
    I = [r for r in jl(f'data/{st}/items.jsonl') if 'other_lines_deleted_s1' in r['cond']]
    for g in (True, False):
        J = [r for r in I if r['named'] == g]; f = [W(r['cond']['name_deleted'])-W(r['cond']['frame_deleted']) for r in J]; c = [np.mean([W(r['cond']['name_deleted'])-W(r['cond'][f'other_lines_deleted_s{k}']) for k in range(1, 6)]) for r in J]
        print(st, 'named' if g else 'other', 'n', len(J), 'words removed beyond the name: frame mean %.1f median %.1f; control mean %.1f median %.1f' % (np.mean(f), np.median(f), np.mean(c), np.median(c)))
for st in ('verified', 'gots'): q = jl(f'raw/{st}/query_lengths.jsonl'); print(st, 'queries cut', sum(x['cut'] for x in q), 'max tokens', max(x['tokens'] for x in q))
fz = json.load(open(f'{ROOT}/FREEZE.json')); bad = []
for f, h in fz['sha256'].items():
    m = hashlib.sha256()
    with open(f'{ROOT}/{f}', 'rb') as x:
        while b := x.read(1 << 20): m.update(b)
    if m.hexdigest() != h: bad.append(f)
print('frozen at', fz['frozen_at'], 'files', len(fz['sha256']), 'changed since', bad)
