"""Shared parts of the second calculation. Written from PROTOCOL.md before the results existed.
Own query reader, own scoring, own interval. Nothing is taken from analyze.py or stats.py (not opened)."""
import sys
sys.dont_write_bytecode = True
import collections, functools, itertools, json, math, os, random, re
import numpy as np
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OPS = ["or", "notest", "lang"]
OLD = ["old_sym_repo", "old_err_repo", "old_file_repo", "old_term_dir", "old_sym_dir", "old_gomethod"]
REPAIR = {"or": ["or_dir_repo", "or_repo", "or_file_repo", "or_bare"],
          "notest": ["nt_err", "nt_term_repo", "nt_sym_repo", "nt_term_dir_repo"],
          "lang": ["la_sym", "la_term", "la_err", "la_term_dir"]}
UNSEEN = {"or": ["or_U_symsym_repo", "or_U_three_repo", "or_U_symsym_dir_repo"],
          "notest": ["nt_U_sym_dir_repo", "nt_U_gomethod_repo", "nt_U_err_repo"],
          "lang": ["la_U_fname", "la_U_gomethod", "la_U_err_repo"]}
OP_OF = {f: op for d in (REPAIR, UNSEEN) for op in OPS for f in d[op]}
GROUP = {**{f: "old" for f in OLD}, **{f: "repair" for op in OPS for f in REPAIR[op]}, **{f: "unseen" for op in OPS for f in UNSEEN[op]}}
N_TEST = {"old": 15, "repair": 10, "unseen": 30}
MARGIN = 0.10
BASES = ["base-1.5b-8shot", "base-7b-8shot"]


def one_frame(op, seed):
    """Frame of the one-frame arm: rotates with the seed, the three operators together."""
    return REPAIR[op][(seed + OPS.index(op)) % 4]


def plan():
    """The 28 runs of the table in the plan, in the planned order of work."""
    r = [("zero", 0, 0)]
    for s in range(8):
        r += [(a, 40, s) for a in (("spread", "one") if s % 2 == 0 else ("one", "spread"))]
    r += [("zero", 0, s) for s in (1, 2, 3)]
    r += [(a, d, s) for d in (160, 12) for s in (0, 1) for a in ("spread", "one")]
    return r


def rname(arm, dose, seed):
    return f"{arm}-d{dose}-s{seed}"


def jl(path):
    with open(path) as fh:
        return [json.loads(x) for x in fh if x.strip()]


# ---------- reading a query ----------
class Broken(ValueError):
    pass


ALIAS = {"r": "repo", "repo": "repo", "f": "file", "file": "file", "t": "type", "type": "type", "sym": "sym",
         "lang": "lang", "case": "case", "content": "content"}
PLAIN_ALT = re.compile(r"[A-Za-z0-9_]+(\|[A-Za-z0-9_]+)+")


class Reader:
    """Recursive reader. Tree nodes: ("and", set), ("or", set), ("not", node), (field, text). Sets drop order and repeats."""

    def __init__(self, q):
        self.q, self.i = q, 0

    def skip(self):
        while self.i < len(self.q) and self.q[self.i].isspace():
            self.i += 1

    def query(self, inside):
        sides, cur = [], []
        while True:
            self.skip()
            if self.i >= len(self.q):
                if inside:
                    raise Broken("open bracket")
                break
            if self.q[self.i] == ")":
                if not inside:
                    raise Broken("stray bracket")
                break
            m = re.compile(r"or(?=[\s)]|$)").match(self.q, self.i)
            if m:
                self.i = m.end()
                sides.append(cur)
                cur = []
            else:
                cur.append(self.part())
        sides.append(cur)
        if not all(sides):
            raise Broken("empty side")
        return group("or", [group("and", s) for s in sides])

    def word_end(self):
        """End of the word that starts here. Spaces inside quotes or brackets belong to the word."""
        j, depth, quoted = self.i, 0, False
        while j < len(self.q):
            c = self.q[j]
            if c == "\\":
                if j + 1 >= len(self.q):
                    raise Broken("ends in backslash")
                j += 2
                continue
            if c == '"':
                quoted = not quoted
            elif not quoted:
                if c.isspace() and depth == 0:
                    break
                if c == "(":
                    depth += 1
                if c == ")":
                    if depth == 0:
                        break
                    depth -= 1
            j += 1
        if quoted or depth:
            raise Broken("not closed")
        return j

    def part(self):
        if self.q[self.i] == "-":
            self.i += 1
            if self.i >= len(self.q) or self.q[self.i].isspace() or self.q[self.i] == ")":
                raise Broken("lone minus")
            return ("not", self.part())
        end = self.word_end()
        word = self.q[self.i:end]
        if word.startswith("(") and first_close(word) == len(word) - 1:
            self.i += 1
            t = self.query(True)
            if self.i != end - 1:
                raise Broken("bracket")
            self.i = end
            return t
        self.i = end
        m = re.match(r"([a-z]+):", word)
        if m and m.group(1) in ALIAS:
            return single(ALIAS[m.group(1)], word[m.end():])
        return single("term", word)


def first_close(w):
    depth, quoted, j = 0, False, 0
    while j < len(w):
        if w[j] == "\\":
            j += 2
            continue
        if w[j] == '"':
            quoted = not quoted
        elif not quoted and w[j] in "()":
            depth += 1 if w[j] == "(" else -1
            if depth == 0:
                return j
        j += 1
    return -1


def group(kind, kids):
    s = set()
    for k in kids:
        s |= k[1] if k[0] == kind else {k}
    return next(iter(s)) if len(s) == 1 else (kind, frozenset(s))


def single(field, v):
    if len(v) >= 2 and v[0] == v[-1] == '"':
        v = re.sub(r"\\(.)", r"\1", v[1:-1], flags=re.S)
    elif '"' in v:
        raise Broken("quote in a word")
    if not v:
        raise Broken("empty value")
    if field == "lang":
        v = {"golang": "go", "ts": "typescript"}.get(v.lower(), v.lower())
    if field == "type" and v == "filename":
        v = "file"
    if field in ("term", "sym"):
        w = v
        if v[0] == "(" and v[-1] == ")":
            w = v[3:-1] if v.startswith("(?:") else v[1:-1]
        if PLAIN_ALT.fullmatch(w):
            return group("or", [(field, x) for x in w.split("|")])
    return (field, v)


@functools.lru_cache(maxsize=None)
def tree(q):
    """Tree of a query, or None when it is broken."""
    try:
        r = Reader(q)
        return r.query(False)
    except Broken:
        return None


def tops(t):
    if t is None:
        return frozenset()
    return t[1] if t[0] == "and" else frozenset([t])


def walk(t):
    if t is None:
        return
    yield t
    if t[0] in ("and", "or"):
        for k in t[1]:
            yield from walk(k)
    elif t[0] == "not":
        yield from walk(t[1])


def is_op(n, op):
    if op == "or":
        return n[0] == "or"
    if op == "lang":
        return n[0] == "lang"
    return n[0] == "not" and n[1][0] == "file" and "test" in n[1][1]


def uses(t, op):
    return any(is_op(n, op) for n in walk(t))


def answer(raw, strict=False):
    """First line with code marks removed. Lines that hold only a code fence are passed over.
    strict: really the first line, even if it is empty or only a fence."""
    lines = raw.split("\n")
    if strict:
        return lines[0].strip().strip("`").strip()
    for x in lines:
        x = x.strip()
        if x and not re.fullmatch(r"`{3,}\w*", x):
            return x.strip("`").strip()
    return ""


KINDS = ["all right", "operator right, other clause wrong", "operator wrong, rest right", "both wrong"]


def score(pred, gold, op):
    """One answer: ok, op_ok, kind (None without operator), valid, missing, added."""
    p, g = tree(pred), tree(gold)
    assert g is not None, gold
    out = {"ok": p is not None and p == g, "op_ok": None, "kind": None, "valid": p is not None, "missing": None,
           "added": [o for o in OPS if o != op and uses(p, o)]}
    if op:
        want = {c for c in tops(g) if is_op(c, op)}
        assert len(want) == 1, gold
        out["op_ok"] = want <= tops(p)
        out["missing"] = p is not None and not uses(p, op)

        def rest(t):
            drop = ("term", "sym") if op == "or" else ()
            return {c for c in tops(t) if not is_op(c, op) and c[0] not in drop}
        rest_ok = p is not None and rest(p) == rest(g)
        out["kind"] = 0 if out["ok"] else 1 if out["op_ok"] else 2 if rest_ok else 3
    return out


# ---------- loading ----------
def missing_runs(raw, test, names):
    """name -> why it cannot be used. No answer is scored here."""
    want, bad = [r["rid"] for r in test], {}
    for n in names:
        p, m = f"{raw}/preds/{n}.jsonl", f"{raw}/meta/{n}.json"
        if not os.path.exists(p):
            bad[n] = "no answers yet"
        elif not os.path.exists(m):
            bad[n] = "answers but no settings file"
        else:
            try:
                got = [r["rid"] for r in jl(p)]
            except json.JSONDecodeError:
                bad[n] = "answer file cut off in the middle of a row"
                continue
            if len(got) != len(want):
                bad[n] = f"{len(got)} rows, not {len(want)}"
            elif len(set(got)) != len(got):
                bad[n] = "repeated rows"
            elif set(got) != set(want):
                bad[n] = "rows of another test set"
    return bad


def all_names():
    return [rname(*r) for r in plan()] + BASES


def load_scores(raw, test, names, strict=False, scorer=score):
    """name -> list of score dicts in the order of the test set."""
    out = {}
    for n in names:
        got = {r["rid"]: r["raw"] for r in jl(f"{raw}/preds/{n}.jsonl")}
        out[n] = []
        for t in test:
            pred = answer(got[t["rid"]] or "", strict)
            out[n].append({**scorer(pred, t["query"], t["op"]), "pred": pred})
    return out


def arr(scores, names, idx, key="ok"):
    return np.array([[float(scores[n][i][key]) for i in idx] for n in names])


# ---------- the interval of the plan ----------
def interval(d, frames, pairs=((0, 4), (1, 5), (2, 6), (3, 7)), overlap=True, item=True, floor=True):
    """d: seeds x items, values -1, 0, 1 (spread minus one-frame). frames: frame of each item.
    Run noise: half squared differences of the repeat pairs, mean over pairs, divided by the number of seeds.
    Item part: variance of the item means inside each frame. Counted twice: the run-by-item residual, from the same pairs."""
    d, frames = np.asarray(d, float), np.asarray(frames)
    S, N = d.shape
    D = d.mean()
    seed = d.mean(1)
    df = len(pairs)
    v_run = np.mean([(seed[a] - seed[b]) ** 2 / 2 for a, b in pairs]) / S
    v_item = v_twice = 0.0
    im = d.mean(0)
    for f in dict.fromkeys(frames.tolist()):
        k = frames == f
        n = k.sum()
        w2 = (n / N) ** 2
        v_item += w2 * im[k].var(ddof=1) / n
        v_twice += w2 * np.mean([(d[a][k] - d[b][k]).var(ddof=1) / 2 for a, b in pairs]) / S / n
    raw_var = v_run + (v_item if item else 0) - (v_twice if overlap and item else 0)
    var = max(raw_var, v_run if floor else 0.0)
    se, tq = math.sqrt(var), st.t.ppf(0.975, df)
    p = 2 * st.t.sf(abs(D) / se, df) if se > 0 else (1.0 if D == 0 else 0.0)
    return {"diff": D, "lo": D - tq * se, "hi": D + tq * se, "half": tq * se, "se": se, "df": df, "p": p,
            "v_run": v_run, "v_item": v_item, "v_twice": v_twice, "floor_used": bool(raw_var < var - 1e-15), "seed_diffs": seed.tolist()}


def interval_all_seeds(d, frames):
    """The older rule: all seeds as noise, S-1 degrees of freedom, plus the item part. Shown only as a sensitivity row."""
    d, frames = np.asarray(d, float), np.asarray(frames)
    S, N = d.shape
    v = d.mean(1).var(ddof=1) / S
    for f in dict.fromkeys(frames.tolist()):
        k = frames == f
        c = d[:, k]
        res = c - c.mean(0) - c.mean(1, keepdims=True) + c.mean()
        v += (k.sum() / N) ** 2 * (c.mean(0).var(ddof=1) - (res ** 2).sum() / ((S - 1) * (k.sum() - 1)) / S) / k.sum()
    se = math.sqrt(max(v, 0))
    tq = st.t.ppf(0.975, S - 1)
    return {"diff": d.mean(), "lo": d.mean() - tq * se, "hi": d.mean() + tq * se}


def sign_flip(x):
    """Exact two-sided sign-flip test on the seed differences (256 flips for 8 seeds)."""
    x = np.asarray(x, float)
    flips = np.array(list(itertools.product([1, -1], repeat=len(x))))
    return float(np.mean(np.abs(flips @ x) >= abs(x.sum()) - 1e-9))


def stuck(a, b):
    return (a > 0.95 and b > 0.95) or (a < 0.05 and b < 0.05)


def verdict(pool, per_op, a, b, op_a, op_b):
    """Outcome table of the plan, in its order. a, b: scores of spread and one-frame arm."""
    s = {o: stuck(op_a[o], op_b[o]) for o in per_op}
    inside = lambda r: r["lo"] > -MARGIN and r["hi"] < MARGIN
    if stuck(a, b) or all(s.values()):
        v = "floor or ceiling"
    elif pool["lo"] > 0:
        v = "spread better"
    elif pool["hi"] < 0:
        v = "one frame better"
    elif inside(pool) and all(inside(per_op[o]) for o in per_op if not s[o]):
        v = "no difference of 10 points"
    elif inside(pool):
        v = "pooled average small, operators differ or not settled"
    else:
        v = "inconclusive"
    small = (v == "spread better" and pool["lo"] < MARGIN) or (v == "one frame better" and pool["hi"] > -MARGIN)
    return {"outcome": v, "stuck": [o for o in s if s[o]], "gain_may_be_small": small}


def pct(x):
    return "   n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:6.1f}"


def row(r):
    return f"{100 * r['diff']:+6.1f}  [{100 * r['lo']:+6.1f}, {100 * r['hi']:+6.1f}]"


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    return o


def load_ready(raw, root):
    """Test rows, or a polite stop with exit code 2 when runs are missing. Nothing is scored before this passes."""
    test = jl(f"{root}/data/test.jsonl")
    bad = missing_runs(raw, test, all_names())
    if bad:
        print(f"Not ready: {len(bad)} of {len(all_names())} runs and baselines are missing or not complete. Nothing was scored.")
        for n, why in bad.items():
            print(f"  {n}: {why}")
        sys.exit(2)
    return test
