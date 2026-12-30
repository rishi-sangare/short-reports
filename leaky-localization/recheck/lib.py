"""Independent recheck code. Imports nothing from ../src."""
import json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def jl(p):
    with open(os.path.join(ROOT, p)) as f:
        return [json.loads(l) for l in f if l.strip()]
def repo_dir(st, repo):
    n = repo.replace('/', '_') + '.git'
    return os.path.join(ROOT, 'repos', 'loc', n) if st == 'loc' else os.path.join(ROOT, 'repos', n)
def git(d, *a, inp=None):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    r = subprocess.run(['git', '--git-dir', d, *a], input=inp, capture_output=True, env=env)
    if r.returncode: raise RuntimeError(r.stderr.decode()[:300])
    return r.stdout
def ls_tree(d, commit):
    out = git(d, 'ls-tree', '-r', '-z', commit)
    res = []
    for e in out.split(b'\0'):
        if not e: continue
        meta, path = e.split(b'\t', 1)
        mode, typ, sha = meta.split()
        if typ == b'blob': res.append((path.decode('utf8', 'surrogateescape'), sha.decode(), mode.decode()))
    return res
def searched(repo, p):
    if not p.endswith('.py'): return False
    parts = p.split('/')
    b = parts[-1]
    if 'tests' in parts[:-1]: return False
    if b.startswith('test_') or b.endswith('_test.py') or b == 'conftest.py': return False
    if repo == 'pytest-dev/pytest' and 'testing' in parts[:-1]: return False
    return True
def patch_files(patch):
    """old paths and new paths by reading the ---/+++ pair and rename lines"""
    files = []; cur = None
    for line in patch.split('\n'):
        m = re.match(r'diff --git a/(.*) b/(.*)$', line)
        if m:
            cur = {'old': m[1], 'new': m[2], 'newfile': False, 'del': False}; files.append(cur); hdr = True; continue
        if cur is None: continue
        if line.startswith('@@'): hdr = False
        if hdr:
            if line.startswith('new file'): cur['newfile'] = True
            if line.startswith('deleted file'): cur['del'] = True
            if line.startswith('rename from '): cur['old'] = line[12:]
            if line.startswith('rename to '): cur['new'] = line[10:]
    return files
PRE = r"[\w.\-/\\:~@+%$<>{}()\[\]=]*"
def mentions(text, base):
    """all (start,end,dir-prefix string) where base name occurs as a whole file name"""
    out = []
    for m in re.finditer(re.escape(base), text, re.I):
        s, e = m.span()
        if e < len(text) and (text[e].isalnum() or (text[e] == '_' and not re.match(r'_+(\W|$)', text[e:]))): continue
        if re.match(r'\.[A-Za-z]', text[e:]) and re.match(r'\.(txt|bak|orig|in|j2|tpl|html|pyc|md|rst|lock)\b', text[e:]): continue
        j = s
        while j > 0 and re.match(r'[\w.\-/\\:~@+%$<>{}]', text[j-1]): j -= 1
        out.append((s, e, text[j:s]))
    return out
def points(prefix, gold):
    """does a mention with this prefix point at gold path? returns True/False"""
    g = gold.lower().split('/')[:-1]
    p = prefix.lower().replace('\\', '/')
    p = re.sub(r'/+', '/', p)
    if p and p[-1] not in '/':
        # chars glued to the base name
        if re.fullmatch(r'[_:~@+%$<>{}]*', p): p = ''        # markdown italics etc
        elif p.endswith('.') and re.search(r'\w\.$', p):       # dotted path pkg.mod.py
            tail = re.search(r'[\w./]+\.$', p)[0].rstrip('.').replace('.', '/').lstrip('/')
            p = tail + '/'
        elif p[-1] in ':@<>{}=%+$~': p = ''
        else:
            return False                                       # xyz-foo.py or xfoo.py is another name
    comp = [c for c in p.split('/') if c not in ('', '.', '..')]
    comp = [c for c in comp]
    if not comp: return True
    if 'site-packages' in comp or 'dist-packages' in comp:
        k = max(i for i, c in enumerate(comp) if c in ('site-packages', 'dist-packages'))
        after = comp[k+1:]
        n = len(after)
        return n <= len(g) and (g[len(g)-n:] == after)
    n = min(len(comp), len(g))
    if n == 0:   # gold at repo root and mention has directories: accept only if URL or absolute? treat as ambiguous
        return None
    # one is a suffix of the other
    if comp[-n:] == g[-n:]: return True
    if len(comp) <= len(g) + 0 and comp[0] in ('a', 'b') and len(comp) > 1 and g[-(len(comp)-1):] == comp[1:]: return True
    if comp in (['a'], ['b']): return None
    return False
def my_tag(text, gold):
    hits = []; amb = []
    for g in gold:
        for s, e, pre in mentions(text, g.split('/')[-1]):
            r = points(pre, g)
            (hits if r else amb).append((g, pre + text[s:e], r))
    return hits, amb
