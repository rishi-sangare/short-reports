import collections, math, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
from build import Tok, py_chunks, py_defs
from common import *
from rank_bm25 import Index, name_matcher, record

DOCS = {"a/base.py": "def save(self): return QuerySet(save)", "b/base.py": "import os\nclass Widget: pass", "c/util.py": "save save widget os"}

def brute(q, mode, boost):
    T = {k: collections.Counter(tokens(k) * boost + tokens(v)) for k, v in DOCS.items()}; av = sum(sum(c.values()) for c in T.values()) / 3; out = []
    for k, c in T.items():
        s = 0; words = tokens(q)
        for w in (words if mode == "sum" else set(words)):
            df = sum(w in x for x in T.values())
            if df: s += math.log(1 + (3 - df + .5) / (df + .5)) * c[w] * 2.2 / (c[w] + 1.2 * (.25 + .75 * sum(c.values()) / av))
        out.append(s)
    return out

def test_index_matches_the_formula():
    t = Tok(); corpus = [(k, "b" + k) for k in DOCS]
    for k, v in DOCS.items(): t.add("b" + k, v); t.add("path:" + k, k)
    for boost in (1, 10):
        ix = Index({"vocab": t.vocab, "docs": t.docs}, corpus, boost)
        for mode in ("sum", "set"): assert np.allclose(ix.score("save the base Widget, save QuerySet base.py", mode), brute("save the base Widget, save QuerySet base.py", mode, boost))

def test_record_and_matcher():
    P = list(DOCS); R = Repo(P + ["tests/t.py"]); r = record(P, np.array([1., 1., 0.]), ["b/base.py", "c/util.py"], 5)
    assert r["top"] == ["a/base.py", "b/base.py"] and r["gold_rank"] == {"b/base.py": 2, "c/util.py": None}
    assert record(P, name_matcher("util.py then b/base.py", R, P), ["b/base.py"], 5)["top"] == ["b/base.py", "c/util.py"]
    assert record(P, name_matcher("no file", R, P), ["b/base.py"], 5)["top"] == []

def test_python_chunks():
    src = "import os\n\n@deco\ndef f(x):\n    def g():\n        return 1\n    return g\n\nclass A(B):\n    x = 1\n    def m(self):\n        a = 1\n        return a\n    def s(self): pass\n"
    assert py_defs(src) == [(3, 7, "function", "f"), (9, 14, "class", "A"), (11, 13, "method", "A.m")]
    ch, bad = py_chunks("pkg", "a.py", src); assert not bad and ch[0].startswith("pkg/a.py\nfunction f\n@deco\ndef f(x):")
    assert py_chunks("pkg", "a.py", "print 'old'")[1] and py_chunks("pkg", "a.py", "X = 1")[0] == ["pkg/a.py\nfile\nX = 1\n"]
