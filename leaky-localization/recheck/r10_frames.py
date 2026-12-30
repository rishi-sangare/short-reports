"""frame_deleted and control texts, checked on all issues of loc and verified against the gold files in git"""
import collections
from lib import *
for st in ('loc', 'verified'):
    c = collections.Counter(); ex = []
    for x in jl(f'data/{st}/items.jsonl'):
        d = repo_dir(st, x['repo']); o = x['cond']['orig']; f = x['cond']['frame_deleted']
        gl = set()
        for g in x['gold']: gl |= {l.strip() for l in git(d, 'cat-file', 'blob', f"{x['commit']}:{g}").decode('utf8', 'replace').split('\n') if len(l.strip()) >= 20}
        bases = [g.split('/')[-1].lower() for g in x['gold']]; prev = None
        for a, b in x['line_spans']:
            l = o[a:b]; s = l.strip(' \t\r`'); s2 = re.sub(r'^(-+>\s*)?\d+[:|]?\s+|^[>+\-|E$]+\s*|^\.\.\.\s*', '', s).strip(' \t`')
            if any(q in l.lower() for q in bases): k = 'has gold file name'
            elif s in gl or s2 in gl: k = 'equals a gold line'
            elif prev is not None and a <= prev+2: k = 'directly below another deleted line'
            else: k = 'other'; ex.append((x['id'], l[:120]))
            c[k] += 1; prev = b
        left = [l for l in f.split('\n') if len(l.strip(' \t\r`')) >= 20 and l.strip(' \t\r`') in gl]
        c['exact gold lines left in frame_deleted'] += len(left)
        if not x['line_spans'] and f != x['cond']['name_deleted']: c['frame differs without spans'] += 1
        for k in range(1, 6):
            t = x['cond'].get(f'other_name_deleted_s{k}')
            if t is not None and not my_tag(t, x['gold'])[0]: c['other_name control lost the gold name'] += 1
            t = x['cond'].get(f'random_words_deleted_s{k}')
            if t is not None and not my_tag(t, x['gold'])[0]: c['random control lost the gold name'] += 1
            t = x['cond'].get(f'other_lines_deleted_s{k}')
            if t is not None:
                if my_tag(t, x['gold'])[0]: c['lines control kept the gold name'] += 1
                n = lambda u: sum(l.strip() in gl for l in u.split('\n'))
                if n(t) != n(x['cond']['name_deleted']): c['lines control removed gold line'] += 1
    print(st, dict(c)); [print('   ', e) for e in ex[:12]]
