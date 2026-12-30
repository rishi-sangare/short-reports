"""Shared constants and small helpers. No model code here."""
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RAW = os.environ.get("CASCADE_RAW") or os.path.join(ROOT, "raw")   # the variable is for tests only
ADAPTERS = os.path.join(ROOT, "adapters")

KINDS = ["sym_in_repo", "sym_any_repo", "error_string", "file_named", "error_not_tests",
         "term_in_dir", "case_exact_no_tests", "sym_in_dir", "go_method_on_type", "or_terms"]
FOLDS = ["all"] + ["hide_" + k for k in KINDS]
PILOT_KIND = "or_terms"

SMALL = "mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16"
BIG = "mlx-community/Qwen2.5-7B-Instruct-4bit"

# Copied word for word from sleuth train/prep.py, so the task is the pilot's task.
REPOS = ["kubernetes", "prometheus", "etcd", "containerd", "grpc-go", "caddy", "hugo", "cli", "cobra", "gin",
         "hono", "vitest"]
SYSTEM = (
    "Translate the developer's request into one Zoekt code search query. "
    "Repositories: " + ", ".join(REPOS) + ". "
    "Filters: repo:^name$, file:regex (file:^dir/ for a directory, -file:_test\\.go$ to exclude Go tests), "
    "sym:Name (definitions), lang:go|typescript, case:yes, type:file (match file names). "
    'Quoted strings are regexes with backslashes doubled, e.g. "func \\\\(c \\\\*T\\\\)". '
    "(a or b) means either. Reply with the query only."
)

N_TEST_Q, N_VALID_Q = 50, 15
BIG_FAMILIAR_Q = 15          # queries per familiar kind for the big model, both phrasings
BUDGET = 0.20
TRAIN_SEED, ITERS = 6, 500


def h(tag, s):
    return hashlib.sha1(f"cascade-shift-v1|{tag}|{s}".encode()).hexdigest()


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def clauses(q):
    """A query as a sorted list of its clauses, so that clause order does not matter. Splits on spaces outside
    quotes and brackets."""
    out, cur, depth, quote, esc = [], "", 0, False, False
    for ch in q.strip():
        if esc:
            esc = False
        elif ch == "\\" and quote:
            esc = True
        elif ch == '"':
            quote = not quote
        elif not quote and ch in "()":
            depth += 1 if ch == "(" else -1
        elif not quote and depth == 0 and ch == " ":
            out.append(cur)
            cur = ""
            continue
        cur += ch
    return sorted(c for c in out + [cur] if c)


ALIAS = {"r": "repo", "f": "file", "l": "lang", "t": "type", "c": "text", "content": "text", "regex": "text"}
FIELDS = {"repo", "file", "lang", "type", "sym", "case", "text"}


def field(clause):
    """Which filter a clause is: repo, file, -file, lang, case, type, sym, or text for a plain word or pattern."""
    m = re.match(r"(-?)([a-z]+):", clause)
    name = ALIAS.get(m[2], m[2]) if m else None
    return m[1] + name if name in FIELDS else "text"


def fields(q):
    """The set of filters a query uses, brackets opened."""
    out = set()
    for c in clauses(q):
        if c.startswith("(") and c.endswith(")") and len(c) > 2:
            out |= fields(c[1:-1])
        elif c != "or":
            out.add(field(c))
    return out


def keeps_filters(pred, gold):
    """True if the answer uses every filter the reference query uses and, for (a or b), names both a and b.
    Spelling, order and extra filters do not matter here; the file set decides about those."""
    both = re.search(r"\((\w+) or (\w+)\)", re.sub(r'"(\\.|[^"\\])*"', "", gold))
    words = set(re.findall(r"\w+", pred))
    return fields(gold) <= fields(pred) and (not both or {both[1], both[2]} <= words)
