import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from common import *

R = Repo(["django/db/models/base.py", "django/core/management/base.py", "src/flask/app.py", "lib/matplotlib/axes/_axes.py", "setup.py", "pkg/setup.py", "cmd/run.go"])
def names(t): return [(t[s:e], n) for s, e, n in mentions(t)]

def test_mentions_spans():
    assert names('File "/usr/lib/python3/site-packages/django/db/models/base.py", line 5') == [("/usr/lib/python3/site-packages/django/db/models/base.py", "usr/lib/python3/site-packages/django/db/models/base.py")]
    assert names("see https://github.com/django/django/blob/main/django/db/models/base.py#L12-L14 ok")[0][0] == "https://github.com/django/django/blob/main/django/db/models/base.py#L12-L14"
    assert names(r"at C:\Py\Lib\site-packages\django\db\models\base.py:33: in f")[0] == (r"C:\Py\Lib\site-packages\django\db\models\base.py:33", "c:/py/lib/site-packages/django/db/models/base.py")
    assert names("(base.py:10:4)")[0] == ("base.py:10:4", "base.py")
    assert names("in `models/base.py`.")[0] == ("models/base.py", "models/base.py")
    assert names("numpy.python and mygo.gopher") == []
    assert names("a.py b.py") == [("a.py", "a.py"), ("b.py", "b.py")]
    assert names("see:base.py")[0][0] == "base.py"

def test_resolve():
    assert set(R.resolve("base.py")) == {"django/db/models/base.py", "django/core/management/base.py"}
    assert R.resolve("models/base.py") == ("django/db/models/base.py",)
    assert R.resolve("x/site-packages/django/core/management/base.py") == ("django/core/management/base.py",)
    assert R.resolve("other/base.py") == ()
    assert R.resolve("a/axes/_axes.py") == ("lib/matplotlib/axes/_axes.py",) and R.resolve("b/run.go") == ("cmd/run.go",)
    assert R.resolve("site-packages/flask/app.py") == ("src/flask/app.py",)
    assert R.resolve("python3/site-packages/matplotlib/axes/_axes.py") == ("lib/matplotlib/axes/_axes.py",)
    assert R.resolve("home/me/pkg/setup.py") == ("pkg/setup.py",)     # the longest agreement wins over the root setup.py
    assert R.resolve("test_base.py") == ()

def test_resolve_installed_and_dotted_paths():
    Q = Repo(["python/ray/data/grouped_data.py", "src/integrations/prefect-dask/prefect_dask/task_runners.py", "sentence_transformers/trainer.py", "scipy/optimize/_minpack_py.py", "libs/jsonplus.py", "ray/other/grouped_data.py"])
    f = lambda t: [Q.resolve(m[2]) for m in mentions(t)]
    assert f('File "/x/lib/python3.10/site-packages/ray/data/grouped_data.py", line 3') == [("python/ray/data/grouped_data.py",)]
    assert f(r"D:\\lib\\site-packages\\prefect_dask\\task_runners.py") == [("src/integrations/prefect-dask/prefect_dask/task_runners.py",)]
    assert f("/x/site-packages/transformers/trainer.py") == [()] and f("in optimize._minpack_py.py despite") == [("scipy/optimize/_minpack_py.py",)]
    assert f("inside _jsonplus.py_ solves") == [("libs/jsonplus.py",)] and f("_unknown.py and a.b.c.py") == [(), ()]

def test_conditions():
    t = "Bug in django/db/models/base.py and base.py line 3. Also app.py and run.go. ModelBase fails, test_base.py too, base class"
    c, f = conditions("x", t, ["django/db/models/base.py"], R, {"ModelBase"})
    assert f["named"] and f["n_gold_mentions"] == 2 and f["k_names"] == 1 and f["placebo_ok"]
    assert "base.py" not in c["name_deleted"].replace("test_base.py", "") and "ModelBase" in c["name_deleted"] and "app.py" in c["name_deleted"]
    assert "ModelBase" not in c["name_symbols_deleted"] and "base class" not in c["name_symbols_deleted"]
    for s in PLACEBO_SEEDS:
        q = c[f"other_name_deleted_s{s}"]; assert "django/db/models/base.py" in q and (("app.py" in q) != ("run.go" in q))
        assert "django/db/models/base.py" in c[f"random_words_deleted_s{s}"] and c[f"random_words_deleted_s{s}"] != t
    assert conditions("x", t, ["django/db/models/base.py"], R, {"ModelBase"})[0] == c          # same seed, same text
    c, f = conditions("x", t, ["django/db/models/base.py"], R, set(), {"django/db/models/base.py", "cmd/run.go"})
    assert f["other_names"] == ["run.go"] and "app.py" in c["other_name_deleted_s1"] and "run.go" not in c["other_name_deleted_s1"]
    c, f = conditions("y", "Nothing here", ["cmd/run.go"], R, set())
    assert not f["named"] and c["orig"] == c["name_deleted"] and not any("other_name" in k or "random" in k for k in c)

def test_tokens():
    assert tokens("HTTPServer.get_queryset x2") == ["httpserver", "http", "server", "get_queryset", "get", "queryset", "x2"]
    assert "queryset" in tokens("get_queryset") and "get_queryset" in tokens("get_queryset")

def test_corpus():
    assert in_corpus("django/test/client.py", "verified", "django/django") and not in_corpus("tests/a/models.py", "verified", "django/django")
    assert not in_corpus("testing/acceptance.py", "verified", "pytest-dev/pytest") and in_corpus("sympy/testing/runtests.py", "verified", "sympy/sympy")
    assert in_corpus("a/b.go", "gots", "x") and not in_corpus("a/b_test.go", "gots", "x") and not in_corpus("a/x.d.ts", "gots", "x")

def test_module_named():
    g = ["django/db/models/query.py"]
    assert module_named("in django.db.models.query.QuerySet", g) and not module_named("django.db.models.query_utils", g) and not module_named("django/db/models/query.py", g)
    assert module_named("see _pytest.logging", ["src/_pytest/logging.py"]) and not module_named("setup", ["setup.py"])

def test_frame_headers():
    def h(l, name="query.py"): return [frame_header(l, (0, len(l)), m) for m in mentions(l) if m[2].endswith(name)]
    for l in ('  File "/x/django/db/models/sql/query.py", line 1263, in add_q', 'File "query.py", line 3', "~/env/lib/query.py in build_filter(self, x)", "File ~/env/query.py:12, in Query.add(self)",
              "lib/query.py:33: in run", "lib/query.py:33: TypeError", "/usr/lib/query.py:44: DeprecationWarning: old call", "query.py:7", '[rank0]:   File "/x/query.py", line 389, in __init__', 'ERROR 11-17 10:00 engine.py:5] File "/x/query.py", line 9, in f'): assert h(l) == [True], l
    for l in ("The bug is in query.py, line 3 of it", "query.py is wrong in many ways", "See query.py", "from query.py import x", "query.py", 'Line 417 of the file "query.py" should look', 'The File "query.py" is wrong'): assert h(l) == [False], l

GOLD = source_lines("def add_q(self):\n    clause, _ = self._add_q(q_object, self.used_aliases)\n    return x\n")

def test_copied_lines():
    c = "clause, _ = self._add_q(q_object, self.used_aliases)"
    for l in (c, "      " + c, "-> 1263 " + c, "1263     " + c, ">   " + c, "- " + c, "`" + c + "`", c + "\r"): assert copied(l, GOLD), l
    assert not copied("return x", GOLD) and not copied("see " + c + " there", GOLD) and GOLD == {c}

def test_frame_deleted():
    t = """Query fails here
Traceback (most recent call last):
  File "/x/django/core/management/base.py", line 5, in run_from_argv
    self.execute(*args, **cmd_options)
  File "/x/django/db/models/base.py", line 1263, in add_q
    old_version_of_the_line(q)
ValueError: something went wrong here
The method clause, _ = nothing copied in this sentence
    clause, _ = self._add_q(q_object, self.used_aliases)
"""
    c, f = conditions("x", t, ["django/db/models/base.py"], R, set(), None, GOLD); d = c["frame_deleted"]
    assert "add_q" not in d and "old_version" not in d and "run_from_argv" in d and "self.execute" in d and "ValueError" in d and "nothing copied" in d
    assert f["frame_heads"] == 1 and f["lines_cut"] == 3 and f["gold_line_left"] == 1 and f["has_traceback"] and f["lines_control_ok"]
    for s in PLACEBO_SEEDS:
        q = c[f"other_lines_deleted_s{s}"]; assert "add_q" in q and "run_from_argv" not in q and "db/models/base.py" not in q and "clause, _ = self._add_q" in q and "old_version" in q
    c, f = conditions("y", "Nothing named\n    clause, _ = self._add_q(q_object, self.used_aliases)", ["cmd/run.go"], R, set(), None, GOLD)
    assert not f["named"] and "clause" not in c["frame_deleted"] and "clause" in c["name_deleted"] and not f["lines_control_ok"]
    c, f = conditions("z", "Nothing here", ["cmd/run.go"], R, set(), None, GOLD); assert c["frame_deleted"] == c["orig"] and f["lines_cut"] == 0

def test_cut_merges_overlaps():
    assert cut("abcdefgh", [(2, 6), (3, 4), (5, 7)]) == "ab h"
