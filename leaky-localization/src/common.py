"""Frozen rules: which files are searched, what counts as naming a file, how names are deleted, how text is tokenised."""
import collections, functools, hashlib, json, os, posixpath, random, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def p(*a): return os.path.join(ROOT, *a)
RAW = {"verified": "verified.parquet", "loc": "locbench.parquet"}           # the two sets that have one base commit per issue
def repo_dir(ds, repo):
    if ds == "gots": return os.path.expanduser(f"~/Work/sleuth/data/repos/{repo}")
    return p("repos", *(["loc"] if ds == "loc" else []), repo.replace("/", "_") + ".git")

# ---------------------------------------------------------------- settings
PLACEBO_SEEDS = [1, 2, 3, 4, 5]
TOPK = 100                      # files kept per ranking
MAX_LINES, MAX_CHARS, MIN_LINES = 60, 2400, 3   # chunk limits, same as the author's older project

# ---------------------------------------------------------------- git (read only)
def git(repo_dir, *args, binary=False, inp=None):
    r = subprocess.run(["git", "-C", repo_dir, *args], input=inp, capture_output=True, check=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "surrogateescape")

def ls_tree(repo_dir, commit):
    """[(path, blob sha)] of every ordinary file at a commit."""
    out = []
    for line in git(repo_dir, "ls-tree", "-r", "-z", commit).split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            mode, kind, sha = meta.split()
            if kind == "blob" and mode != "120000": out.append((path, sha))
    return out

def read_blobs(repo_dir, shas):
    """Yield (sha, text). Uses git cat-file, so the working tree is never touched."""
    shas = list(shas)
    for i in range(0, len(shas), 2000):
        part = shas[i:i + 2000]
        buf = git(repo_dir, "cat-file", "--batch", binary=True, inp=("\n".join(part) + "\n").encode())
        pos = 0
        for s in part:
            nl = buf.index(b"\n", pos); head = buf[pos:nl].split()
            assert head[0].decode() == s and head[1] == b"blob", head
            n = int(head[2]); yield s, buf[nl + 1:nl + 1 + n].decode("utf-8", "replace"); pos = nl + 1 + n + 1

# ---------------------------------------------------------------- which files are searched
# Go/TypeScript: exactly the old project's gold-file rules, so every file that could be gold is searched, and only those.
GOTS_SRC = re.compile(r"\.(go|ts|tsx|js|mjs|cjs)$")
GOTS_SKIP = re.compile(r"(_test\.go$|\.test\.[jt]sx?$|\.spec\.[jt]sx?$|(^|/)(test|tests|testdata|testing|e2e|__tests__|test-utils|fixtures?)/"
                       r"|\.pb\.go$|\.pb\.gw\.go$|zz_generated|_generated\.go$|generated\.[a-z]+$|(^|/)generated/|\.gen\.go$|_string\.go$"
                       r"|(^|/)vendor/|node_modules/|\.d\.ts$)")
# Python: test files out. "django/test/" and "sympy/testing/" are library code, so only tests/ directories and test_ files go.
PY_SKIP = re.compile(r"((^|/)tests/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$)")

def in_corpus(path, dataset, repo):
    if dataset == "gots": return bool(GOTS_SRC.search(path)) and not GOTS_SKIP.search(path)
    if repo == "pytest-dev/pytest" and path.startswith("testing/"): return False
    return path.endswith(".py") and not PY_SKIP.search(path)

# ---------------------------------------------------------------- finding file names in text
_EXT = r"(?:pyx|pyi|pyc|py|go|tsx|ts|jsx|js|mjs|cjs|mts|cts)"
_NAME = re.compile(r"[\w\-]+(?:\.[\w\-]+)*\." + _EXT + r"(?![A-Za-z0-9]|_\w)", re.I)
_RIGHT = re.compile(r"(?:\?[\w=&%.\-]+)?(?:#[\w\-]+|(?::\d+){1,2})?")
_LEFT_OK = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-~+@%/\\")

def mentions(text):
    """Every file name in the text as (start, end, normalised path). The span takes in directories, drive, URL and line number."""
    out, last = [], 0
    for m in _NAME.finditer(text):
        s, e = m.span()
        if s < last: continue
        # Walk left over path characters, but only if the name really is the tail of a path.
        if s > 0 and text[s - 1] in "/\\":
            while s > last and text[s - 1] in _LEFT_OK: s -= 1
            if s >= 3 and text[s] == "/" and text[s - 1] == ":":        # scheme://host/path
                k = s - 1
                while k > last and text[k - 1].isalpha(): k -= 1
                if text[k:s + 2] in ("http://", "https://", "file://"): s = k
            elif s >= 2 and text[s] in "\\/" and text[s - 1] == ":" and text[s - 2].isalpha(): s -= 2   # C:\
        raw = text[s:e]
        e = _RIGHT.match(text, e).end()
        out.append((s, e, norm(raw))); last = e
    return out

def norm(raw):
    q = re.sub(r"[\\/]+", "/", raw).lower()
    q = re.sub(r"^(https?|file):/", "", q)
    q = re.sub(r"\.pyc$", ".py", q)
    parts = [c for c in q.split("/") if c not in ("", ".", "..", "...", "~")]
    return "/".join(parts)

def _tails(f):
    f = f.lower(); return {f, re.sub(r"^(src|lib)/", "", f)}

class Repo:
    """All file paths of one commit, used to decide which file a mention points at."""
    def __init__(self, paths):
        self.by_base = collections.defaultdict(list)
        for x in paths: self.by_base[posixpath.basename(x).lower()].append(x)

    @functools.lru_cache(maxsize=200000)
    def resolve(self, men):
        """Repository files a normalised mention can point at. A bare name points at every file with that base name.
        A mention with directories points at the files whose path agrees with it for the longest stretch."""
        base = posixpath.basename(men); cand = self.by_base.get(base, [])
        if not cand:                                # "optimize._minpack_py.py" is a dotted path; "_name.py_" is Markdown for italics
            stem, ext = base.rsplit(".", 1)
            if "." in stem: return self.resolve(posixpath.join(posixpath.dirname(men), stem.replace(".", "/") + "." + ext))
            if base.startswith("_"): return self.resolve(posixpath.join(posixpath.dirname(men), base.lstrip("_"))) if base.lstrip("_") in self.by_base else ()
        if "/" not in men: return tuple(cand)
        inst = re.split(r"(?:^|/)(?:site|dist)-packages/", men)[-1]             # installed path: in a repository the package may sit in any folder, such as python/ray/data
        if inst != men and "/" in inst:
            hit = [f for f in cand if ("/" + f.lower()).endswith("/" + inst)]
            if hit: return tuple(hit)
        best, hit = 0, []
        for f in cand:
            n = 0
            for t in _tails(f):
                if t == men or t.endswith("/" + men): n = max(n, len(men))
                elif men.endswith("/" + t): n = max(n, len(t))
            if n > best: best, hit = n, [f]
            elif n and n == best: hit.append(f)
        if not hit and men[:2] in ("a/", "b/"): return self.resolve(men[2:])        # "a/axis.py" in a pasted diff
        return tuple(hit)

# ---------------------------------------------------------------- deleting names
def cut(text, spans):
    """Replace every span by one space. Overlapping spans count as one."""
    out, pos = [], 0
    for s, e in sorted(spans):
        if out and s < pos: pos = max(pos, e); continue
        out += [text[pos:s], " "]; pos = e
    return "".join(out) + text[pos:]

WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

def split_mentions(text, gold, repo):
    """(gold mentions, mentions of other real files of the repository, everything else that looks like a file)"""
    g, o, x = [], [], []; gs = set(gold)
    for m in mentions(text):
        r = repo.resolve(m[2]); (g if gs & set(r) else o if r else x).append(m)
    return g, o, x

# ---------------------------------------------------------------- stack frames and copied source lines
MIN_LINE = 20                   # a copied source line must have at least this many characters
def line_spans(text):
    out, pos = [], 0
    for l in text.split("\n"): out.append((pos, pos + len(l))); pos += len(l) + 1
    return out

_MARK = re.compile(r"^(?:(?:-+>\s*)?\d+[:|]?\s+|(?:>+|[+\-|]|E|\.\.\.|\$|In \[\d*\]:|\[\w+\]:)\s*)")
def source_forms(line):
    """The line without outer blanks and backticks, and again without one leading mark: a line number, an arrow, a quote or a diff sign."""
    a = line.strip(" \t\r`"); b = _MARK.sub("", a, count=1).strip(" \t`"); return {a, b} if len(b) >= MIN_LINE else {a}
def source_lines(text): return {x for x in (l.strip() for l in text.split("\n")) if len(x) >= MIN_LINE}
def copied(line, gold_lines): return any(len(x) >= MIN_LINE and x in gold_lines for x in source_forms(line))

_HEAD_L = re.compile(r"^(?:.*?\bFile\s+|[\s>|E*#\-0-9.]*)[\"'`(<\[]*$")          # log prefixes such as "[rank0]:" may stand before File
_HEAD_R = re.compile(r"^[\"'`)>\]]*(?:\([^()]*\))?[\"'`]*,?\s*(?P<line>line\s+\d+)?[,:]?\s*(?P<fn>in\s+[\w.<>]+\s*(?P<call>\(.*|:?[\"'`)]*\s*$))?(?P<err>:?\s*[\w.]*(?:Error|Exception|Warning)\b.*)?\s*$")
def frame_header(text, line, men):
    """Is this whole line a stack-frame header for the file name `men`? Python, IPython and pytest forms. Prose that mentions a file is not."""
    (s, e), (a, b) = line, men[:2]
    if not (s <= a and b <= e) or not _HEAD_L.match(text[s:a]): return False
    m = _HEAD_R.match(text[b:e].rstrip()); numbered = bool(re.search(r":\d+$", text[a:b]))
    return bool(m) and bool(m["line"] or m["fn"] or numbered)

def frame_lines(text, ment, gold_lines):
    """Line spans to delete with the frames of the files in `ment`: the header, the source line under it, the numbered block under an IPython header,
    and, anywhere in the text, every line that equals a source line of a gold file. Also the number of headers found."""
    L = line_spans(text); hit = set(); heads = 0
    for i, sp in enumerate(L):
        if any(frame_header(text, sp, m) for m in ment):
            heads += 1; hit.add(i); j = i + 1
            if j < len(L) and re.search(r"line\s+\d+", text[slice(*sp)]) and text[slice(*L[j])].strip() and not mentions(text[slice(*L[j])]): hit.add(j)      # Python prints one source line under the header
            while j < len(L) and re.match(r"^\s*(?:-+>\s*)?\d+\s", text[slice(*L[j])]): hit.add(j); j += 1                                                    # IPython prints a numbered block
        elif gold_lines and copied(text[slice(*sp)], gold_lines): hit.add(i)
    return [L[i] for i in sorted(hit)], heads

def module_named(text, gold):
    """Does the text spell out the dotted module path of a gold Python file, such as django.db.models.query? A weaker hint than the file name."""
    mods = [re.sub(r"^(src|lib)/", "", g)[:-3].replace("/", ".") for g in gold if g.endswith(".py")]
    return any(re.search(r"(?<![\w.])" + re.escape(re.sub(r"\.__init__$", "", m)) + r"(?!\w)", text) for m in mods if "." in m)

def conditions(iid, text, gold, repo, gold_symbols, searched=None, gold_lines=frozenset()):
    """All versions of one issue. Returns {condition: text} and a dict of facts about the edit.
    The other-name control only deletes names of files that are searched (searched=None means all). Test files are left out of it,
    because a name like test_discretization.py repeats the words of the gold file _discretization.py."""
    g, o, x = split_mentions(text, gold, repo)
    out = {"orig": text, "name_deleted": cut(text, [m[:2] for m in g])}
    # secondary: also the file stem and every symbol defined only in the gold files
    stems = {posixpath.basename(f).rsplit(".", 1)[0] for f in gold}; stems = {s for s in stems if len(s) >= 4 and s != "__init__"}
    t = out["name_deleted"]
    out["name_symbols_deleted"] = WORD.sub(lambda m: " " if m.group() in stems or m.group() in gold_symbols else m.group(), t)
    # key secondary: also the gold stack frames and every line copied from a gold file. Unlike the name, copied lines also occur in "other" issues.
    names = [m[:2] for m in g]; lines, heads = frame_lines(text, g, gold_lines); out["frame_deleted"] = cut(text, names + lines)
    after = out["name_deleted"].split("\n"); L = line_spans(text); busy = set(lines)
    pool = [sp for sp in L if sp not in busy and len(text[slice(*sp)].strip()) >= MIN_LINE and not any(s < sp[1] and sp[0] < e for s, e in names)]
    frames = {sp for sp in pool if any(frame_header(text, sp, m) for m in o + x)}
    if lines and len(pool) >= len(lines):       # control: as many whole lines that do not come from a gold file, stack-frame headers of other files first
        for sd in PLACEBO_SEEDS:
            rng = random.Random(f"{iid}|lines|{sd}"); pick = sorted(pool, key=lambda sp: (sp not in frames, rng.random()))[:len(lines)]
            out[f"other_lines_deleted_s{sd}"] = cut(text, names + pick)
    facts = {"frame_heads": heads, "lines_cut": len(lines), "line_spans": [list(x) for x in lines], "gold_line_left": sum(copied(l, gold_lines) for l in after), "lines_control_ok": bool(lines) and len(pool) >= len(lines),
             "has_traceback": bool(re.search(r"Traceback \(most recent|^.*File \"[^\"]+\", line \d+", text, re.M)), "named": bool(g), "n_gold_mentions": len(g), "gold_mentions": sorted({m[2] for m in g}),
             "n_other_mentions": len(o), "other_names": sorted({posixpath.basename(m[2]) for m in o if (searched is None or set(repo.resolve(m[2])) & searched)
                             and posixpath.basename(m[2]) not in {posixpath.basename(f).lower() for f in gold}}),
             "n_unresolved": len(x), "n_words": len(WORD.findall(text)), "unique_pointer": any(len(repo.resolve(m[2])) == 1 for m in g),
             "module_left": module_named(out["name_deleted"], gold), "spans": [list(m[:2]) for m in g], "stem_left": sorted({w for w in WORD.findall(out["name_deleted"]) if w in stems}),
             "symbols_left": sorted({w for w in WORD.findall(out["name_deleted"]) if w in gold_symbols})}
    if g:
        k = len({posixpath.basename(m[2]) for m in g}); others = facts["other_names"]
        facts["k_names"] = k; facts["placebo_ok"] = len(others) >= k
        cutwords = sum(len(WORD.findall(text[s:e])) for s, e, _ in g); facts["words_cut"] = cutwords
        # words outside every file mention, for the random-word control
        busy = [m[:2] for m in g + o + x]; free = [w.span() for w in WORD.finditer(text) if not any(s < w.end() and w.start() < e for s, e in busy)]
        facts["n_free_words"] = len(free)
        for sd in PLACEBO_SEEDS:
            rng = random.Random(f"{iid}|{sd}")
            if facts["placebo_ok"]:
                pick = set(rng.sample(others, k))
                out[f"other_name_deleted_s{sd}"] = cut(text, [m[:2] for m in o if posixpath.basename(m[2]) in pick])
            rng = random.Random(f"{iid}|words|{sd}")
            out[f"random_words_deleted_s{sd}"] = cut(text, rng.sample(free, min(cutwords, len(free))))
    return out, facts

# ---------------------------------------------------------------- symbols
PY_DEF = re.compile(r"^[ \t]*(?:async[ \t]+)?(?:def|class)[ \t]+(\w+)", re.M)
def only_in_gold(defs, gold):
    """defs: name -> set of files. Names of 4+ letters, not dunder, defined in gold files and nowhere else in the corpus."""
    gs = set(gold)
    return {n for n, fs in defs.items() if len(n) >= 4 and not n.startswith("__") and fs <= gs}

# ---------------------------------------------------------------- tokeniser for BM25
_SUB = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
def tokens(text):
    """Whole identifiers in lower case, plus their camelCase and snake_case parts of 2+ letters. No stop words, no stemming."""
    out = []
    for w in WORD.findall(text):
        out.append(w.lower()); parts = _SUB.findall(w)
        if len(parts) > 1: out += [x.lower() for x in parts if len(x) > 1]
    return out

# ---------------------------------------------------------------- small helpers
def sha(s): return hashlib.sha256(s.encode("utf-8", "surrogatepass")).hexdigest()[:24]
def read_jsonl(f): return [json.loads(l) for l in open(f, encoding="utf-8")] if os.path.exists(f) else []
def write_jsonl(f, rows):
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        for r in rows: h.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(f + ".tmp", f)
