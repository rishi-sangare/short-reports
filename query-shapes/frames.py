"""The query frames. A frame is a list of parts; parts fix both the gold query
and the plain-English constraints that the request must state."""
import re

REPOS = ["kubernetes", "prometheus", "etcd", "containerd", "grpc-go", "caddy", "hugo", "cli", "cobra", "gin", "hono", "vitest"]
TS_REPOS = ["hono", "vitest"]
OPS = ["or", "notest", "lang"]

# Copied without change from train/prep.py in the source project. All three
# operators are described here in every condition.
SYSTEM = (
    "Translate the developer's request into one Zoekt code search query. "
    "Repositories: " + ", ".join(REPOS) + ". "
    "Filters: repo:^name$, file:regex (file:^dir/ for a directory, -file:_test\\.go$ to exclude Go tests), "
    "sym:Name (definitions), lang:go|typescript, case:yes, type:file (match file names). "
    'Quoted strings are regexes with backslashes doubled, e.g. "func \\\\(c \\\\*T\\\\)". '
    "(a or b) means either. Reply with the query only."
)

# frame -> (operator or None, main part, extra parts)
OLD = {
    "old_sym_repo": (None, "sym", ["repo"]),
    "old_err_repo": (None, "err", ["repo"]),
    "old_file_repo": (None, "fname", ["repo"]),
    "old_term_dir": (None, "term", ["dir", "repo"]),
    "old_sym_dir": (None, "sym", ["dir", "repo"]),
    "old_gomethod": (None, "gometh", ["repo"]),
}
REPAIR = {
    "or": {"or_dir_repo": ("or", "or", ["dir", "repo"]), "or_repo": ("or", "or", ["repo"]),
           "or_file_repo": ("or", "or", ["infile", "repo"]), "or_bare": ("or", "or", [])},
    "notest": {"nt_err": ("notest", "err", []), "nt_term_repo": ("notest", "term", ["repo"]),
               "nt_sym_repo": ("notest", "sym", ["repo"]), "nt_term_dir_repo": ("notest", "term", ["dir", "repo"])},
    "lang": {"la_sym": ("lang", "sym", []), "la_term": ("lang", "term", []),
             "la_err": ("lang", "err", []), "la_term_dir": ("lang", "term", ["dir"])},
}
UNSEEN = {
    "or": {"or_U_symsym_repo": ("or", "orsym", ["repo"]), "or_U_three_repo": ("or", "or3", ["repo"]),
           "or_U_symsym_dir_repo": ("or", "orsym", ["dir", "repo"])},
    "notest": {"nt_U_sym_dir_repo": ("notest", "sym", ["dir", "repo"]), "nt_U_gomethod_repo": ("notest", "gometh", ["repo"]),
               "nt_U_err_repo": ("notest", "err", ["repo"])},
    "lang": {"la_U_fname": ("lang", "fname", []), "la_U_gomethod": ("lang", "gometh", []),
             "la_U_err_repo": ("lang", "err", ["repo"])},
}
FRAMES = dict(OLD)
for d in (REPAIR, UNSEEN):
    for op in OPS:
        FRAMES.update(d[op])
LANG_WORD = {"go": "Go", "typescript": "TypeScript"}


def quote_literal(text):
    r = re.sub(r"([\\.+*?()|\[\]{}^$])", r"\\\1", text)
    return '"' + r.replace("\\", "\\\\").replace('"', '\\"') + '"'


def esc(s):
    return re.sub(r"([\\.+*?()|\[\]{}^$])", r"\\\1", s)


def render(frame, f):
    """Gold query from facts f."""
    op, main, extra = FRAMES[frame]
    a = f.get("names", [])
    head = {
        "sym": lambda: "sym:" + a[0], "term": lambda: a[0], "err": lambda: quote_literal(f["error"]),
        "fname": lambda: "type:file file:" + esc(f["file"]) + "$",
        "gometh": lambda: '"func \\\\(\\\\w+ \\\\*?' + f["receiver"] + "\\\\) " + f["method"] + '\\\\("',
        "or": lambda: f"({a[0]} or {a[1]})", "or3": lambda: f"({a[0]} or {a[1]} or {a[2]})",
        "orsym": lambda: f"(sym:{a[0]} or sym:{a[1]})"}[main]()
    q = []
    if op == "lang":
        q.append("lang:" + f["lang"])
    q.append(head)
    if "infile" in extra:
        q.append("file:" + esc(f["file"]) + "$")
    if "dir" in extra:
        q.append("file:^" + esc(f["dir"]) + "/")
    if "repo" in extra:
        q.append("repo:^" + esc(f["repo"]) + "$")
    if op == "notest":
        q.append("-file:_test\\.go$")
    return " ".join(q)


def constraints(frame, f):
    """Plain-English facts the request must state."""
    op, main, extra = FRAMES[frame]
    a = f.get("names", [])
    c = [{
        "sym": lambda: f'find where {a[0]} is defined (say "defined" or "definition")',
        "term": lambda: f"find code that mentions {a[0]}",
        "err": lambda: f'find the exact error text "{f["error"]}"',
        "fname": lambda: f"find files named {f['file']}",
        "gometh": lambda: f'find the method {f["method"]} on the type {f["receiver"]} (say "method")',
        "or": lambda: f"find code that mentions {a[0]} or {a[1]} (either one is enough)",
        "or3": lambda: f"find code that mentions {a[0]} or {a[1]} or {a[2]} (any one is enough)",
        "orsym": lambda: f'find where {a[0]} or {a[1]} is defined (either one is enough; give both names and say "defined" or "definition")'}[main]()]
    if "infile" in extra:
        c.append(f"only in files named {f['file']}")
    if "dir" in extra:
        c.append(f"only under the directory {f['dir']}/")
    if "repo" in extra:
        c.append(f"only in the {f['repo']} repository")
    if op == "lang":
        c.append(f"only {LANG_WORD[f['lang']]} code")
    if op == "notest":
        c.append("leave out test files")
    return c


SYNTAX_RE = re.compile(r"\b(repo|sym|file|lang|case|type|content|term):|\^|\$\s|-file|_test\.go")
TEST_RE = re.compile(r"\b(unit |non-?)?tests?\b|\btesting\b", re.I)
EXCL_RE = re.compile(r"exclud|\bnot\b|n't\b|without|skip|ignor|omit|except|leav\w*\b.{0,30}\bout\b|leaving out|non-?test|\bno\b|outside|other than|filter\w* out|minus", re.I)
DEF_RE = re.compile(r"\bdefin|\bdeclar|\bimplement", re.I)
GO_RE = re.compile(r"\bGo\b(?! to\b)|\bgolang\b", re.I)
GO_CASED = re.compile(r"\bGo\b(?! to\b)|\b[Gg]olang\b|\bGO\b")
TS_RE = re.compile(r"\btypescript\b", re.I)
OR_RE = re.compile(r"\bor\b", re.I)


def check(text, frame, f):
    """Why a request is unusable, or None. Every gold fact must be stated in
    the request, and no constraint may be stated that the gold lacks."""
    op, main, extra = FRAMES[frame]
    n = len(text.split())
    if n < 3 or n > 60:
        return "length"
    if re.search(r"natural question|\d+ (to|-) \d+ words|\b(extra|other|additional|further) (condition|constraint|filter|restriction)", text, re.I):
        return "prompt echo"
    rest = text
    facts = list(f.get("names", [])) + [f[k] for k in ("error", "method", "receiver") if k in f]
    if "file" in f:
        facts.append(f["file"])
    if "dir" in f:
        facts.append(f["dir"])
    for x in sorted(facts, key=len, reverse=True):
        pat = r"(?<![A-Za-z0-9_])" + re.escape(x) + r"(?![A-Za-z0-9_])"
        if x == f.get("error"):  # the exact text must be in quotes, so that its end is clear
            pat = "[\"'\u201c`]" + re.escape(x) + "[\"'\u201d`]"
        if x == f.get("dir"):  # pkg/api then "/" is fine, pkg/api/kubernetes is another directory
            pat = r"(?<![A-Za-z0-9_/])" + re.escape(x) + r"(?!/?[A-Za-z0-9_])"
        if not re.search(pat, rest):
            return "missing fact"
        rest = re.sub(pat, " @ ", rest)
    if SYNTAX_RE.search(rest):
        return "query syntax"
    if main == "gometh" and not re.search(r"\bmethods?\b", rest, re.I):
        return "missing the word method"
    for r in REPOS:
        if re.search(r"(?<![\w-])" + re.escape(r) + r"(?![\w-])", rest, re.I) and not ("repo" in extra and r == f["repo"]):
            return "extra repository"
    if "repo" in extra and not re.search(r"(?<![\w-])" + re.escape(f["repo"]) + r"(?![\w-])", rest, re.I):
        return "missing repository"
    if op == "notest":
        if not (TEST_RE.search(rest) and EXCL_RE.search(rest)):
            return "missing test exclusion"
    elif TEST_RE.search(rest):
        return "extra test constraint"
    if op == "lang":
        want, other = (GO_CASED, TS_RE) if f["lang"] == "go" else (TS_RE, GO_CASED)
        if not want.search(rest):
            return "missing language"
        if other.search(rest):
            return "extra language"
    elif GO_CASED.search(rest) or TS_RE.search(rest):
        return "extra language"
    if op == "or":
        gaps = re.split("@", rest)
        if not OR_RE.search(rest) and "either" not in rest.lower():
            return "missing or"
        if re.search(r"@\W+(and|&)\W+@|\bboth\b|\ball (three|of)\b", rest, re.I):
            return "says and"
    elif OR_RE.search(rest) or re.search(r"\beither\b", rest, re.I):
        return "extra or"
    needs_def = main in ("sym", "orsym")
    if needs_def and not DEF_RE.search(rest):
        return "missing definition"
    if not needs_def and main != "gometh" and DEF_RE.search(rest):
        return "extra definition"
    if re.search(r"case[- ]sensitive|exact case|exact (upper|lower)", rest, re.I):
        return "extra case constraint"
    if "dir" not in extra and re.search(r"\b(directory|folder|subdirectory)\b", rest, re.I):
        return "extra directory"
    return None
