"""Frozen canonicaliser for the query language. Two queries count as the same
answer only if canon(a) == canon(b).

Accepted as equal (each rule was checked against the Zoekt search tool, see
tests/test_canon.py):
  1. clause order and extra spaces do not matter where clauses are ANDed
  2. member order inside an 'or' group does not matter; repeats are dropped
  3. extra parentheses do not matter
  4. A|B, "A|B", (A|B) equal (A or B); sym:A|B and sym:(A|B) equal
     (sym:A or sym:B). Only for plain names, never for longer regexes.
  5. a top-level 'A or B' equals '(A or B)' only when nothing else is in the
     query. 'A or B repo:x' means 'A, or (B in x)', so it stays different.
  6. aliases: f: = file:, r: = repo:, t: = type:, type:filename = type:file,
     lang:golang = lang:go, lang:ts = lang:typescript, lang ignores case
  7. a quoted string equals the same bare regex after one unescape
Not accepted: a different regex, even one that finds the same files (for
example repo:cli for repo:^cli$, or content:X for X), 'OR' in capitals (Zoekt
reads it as a word), any missing or added clause, any change of letter case in
a name.
"""
import re

FIELDS = {"repo": "repo", "r": "repo", "file": "file", "f": "file", "sym": "sym", "lang": "lang",
          "case": "case", "type": "type", "t": "type", "content": "content"}
FIELD_RE = re.compile(r"^(repo|r|file|f|sym|lang|case|type|t|content):(.*)$", re.S)
ALT_RE = re.compile(r"^(?:\((?:\?:)?)?([A-Za-z0-9_]+(?:\|[A-Za-z0-9_]+)+)\)?$")
LANGS = {"golang": "go", "ts": "typescript"}


class Bad(ValueError):
    pass


def split(q):
    """Split on spaces outside quotes and parentheses."""
    out, cur, depth, inq, esc = [], "", 0, False, False
    for ch in q:
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            inq = not inq
        elif not inq and ch == "(":
            depth += 1
        elif not inq and ch == ")":
            depth -= 1
            if depth < 0:
                raise Bad("unbalanced )")
        elif not inq and depth == 0 and ch.isspace():
            if cur:
                out.append(cur)
            cur = ""
            continue
        cur += ch
    if inq or depth or esc:
        raise Bad("unbalanced quote, bracket or escape")
    return out + ([cur] if cur else [])


def wraps(s):
    """True if s is one bracketed group: '(' ... its own ')'."""
    if not (s.startswith("(") and s.endswith(")")):
        return False
    try:
        split(s[1:-1])
        return True
    except Bad:
        return False


def value(v):
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return re.sub(r"\\(.)", r"\1", v[1:-1], flags=re.S)
    if '"' in v:
        raise Bad("quote inside a word")
    return v


def join(kind, kids):
    flat = []
    for k in kids:
        flat += k[1] if k[0] == kind else [k]
    flat = sorted(set(flat), key=repr)
    return flat[0] if len(flat) == 1 else (kind, tuple(flat))


def leaf(field, v):
    if not v:
        raise Bad("empty value")
    if field == "lang":
        v = LANGS.get(v.lower(), v.lower())
    if field == "type" and v == "filename":
        v = "file"
    m = ALT_RE.match(v) if field in ("term", "sym") else None
    if m and v.startswith("(") == v.endswith(")"):
        return join("or", [(field, x) for x in m.group(1).split("|")])
    return (field, v)


def unit(s):
    if s.startswith("-"):
        if len(s) == 1:
            raise Bad("lone minus")
        return ("not", unit(s[1:]))
    if wraps(s):
        return expr(s[1:-1])
    m = FIELD_RE.match(s)
    if m:
        return leaf(FIELDS[m.group(1)], value(m.group(2)))
    return leaf("term", value(s))


def expr(q):
    groups = [[]]
    for p in split(q):
        if p == "or":
            groups.append([])
        else:
            groups[-1].append(unit(p))
    if any(not g for g in groups):
        raise Bad("empty side of or, or empty query")
    return join("or", [join("and", g) for g in groups])


def canon(q):
    """Canonical tree, or ('bad', text) which never equals a gold query."""
    try:
        return expr(q)
    except Bad:
        return ("bad", q)


def nodes(t):
    yield t
    if t[0] in ("and", "or"):
        for k in t[1]:
            yield from nodes(k)
    elif t[0] == "not":
        yield from nodes(t[1])


def clauses(t):
    return set(t[1]) if t[0] == "and" else {t}


def is_op(node, op):
    if op == "or":
        return node[0] == "or"
    if op == "notest":
        return node[0] == "not" and node[1][0] == "file" and "test" in node[1][1]
    if op == "lang":
        return node[0] == "lang"
    raise KeyError(op)


def has_op(t, op):
    """The operator is used anywhere, right or wrong."""
    return any(is_op(n, op) for n in nodes(t))


def op_right(pred, gold, op):
    """The gold operator clause appears as a top-level clause of the prediction."""
    want = {c for c in clauses(gold) if is_op(c, op)}
    assert len(want) == 1, (gold, op)
    return want <= clauses(pred)
