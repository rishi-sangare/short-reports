"""analyze.py on made-up raw files whose answer is known by construction."""
import json, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pytest
import analyze
from common import PLACEBO_SEEDS, write_jsonl
from stats import *

def make(tmp, cells):
    """cells: list of (repo, named, hit before, hit after, how many). One gold file per issue. A hit is rank 1, a miss is rank 9."""
    F, B, D = [], [], []; n = 0
    rec = lambda h: {"top": ["g.py", "x.py"] if h else ["x.py", "y.py"], "score": [2, 1], "gold_rank": {"g.py": 1 if h else 9}}
    for repo, named, a, b, k in cells:
        for _ in range(k):
            i = f"i{n}"; n += 1; res = {}
            for s in ("bm25", "bm25_path10", "bm25_path40", "bm25_binary"): res |= {f"{s}|orig": rec(a), f"{s}|name_deleted": rec(b)}
            res |= {"name_matcher|orig": rec(named), "name_matcher|name_deleted": rec(False), "bm25|name_symbols_deleted": rec(b), "bm25|frame_deleted": rec(b)}
            if named:
                for sd in PLACEBO_SEEDS: res |= {f"bm25|other_name_deleted_s{sd}": rec(a), f"bm25|random_words_deleted_s{sd}": rec(a)}
            F.append({"id": i, "repo": repo, "named": named, "gold": ["g.py"], "gold_mentions": ["g.py"] if named else [], "stem_left": [], "symbols_left": [], "unique_pointer": named})
            B.append({"id": i, "repo": repo, "res": res}); D.append({"id": i, "repo": repo, "res": {k.replace("bm25|", "dense|"): v for k, v in res.items() if k.startswith("bm25|")}})
    d = tmp / "raw" / "loc"; d.mkdir(parents=True)
    for nme, x in (("facts", F), ("bm25", B), ("dense", D)): write_jsonl(str(d / f"{nme}.jsonl"), x)
    return analyze.main(["--raw", str(tmp / "raw"), "--out", str(tmp / "out"), "--sets", "loc", "--nb", "1000"])

REPOS = [f"r{i}" for i in range(12)]

def test_known_answer(tmp_path):
    # every repo: named 8 of 10 hit, 1 lost and 0 gained after deletion; other 5 of 10 hit. gap .3, effect .1, rest .2 in every repo
    c = []
    for r in REPOS: c += [(r, True, 1, 1, 7), (r, True, 1, 0, 1), (r, True, 0, 0, 2), (r, False, 1, 1, 5), (r, False, 0, 0, 5)]
    x = make(tmp_path, c); m = x["sets"]["loc"]["main"]["bm25"]
    assert (m["gap"]["est"], m["effect"]["est"], m["rest"]["est"]) == (.3, .1, .2) and (m["lost"], m["gained"]) == (12, 0)
    assert m["rest"]["repo_ci"] == [.2, .2]                      # identical repositories: nothing varies between them
    assert m["score_drop_if_filtered"] == .15 and m["score_drop_if_deleted"] == .05
    assert x["primary"]["gates_all_pass"] and x["primary"]["reads_as"].startswith("above 0")
    s = x["sets"]["loc"]["secondary"]
    assert s["bm25_vs_random_words_deleted"]["drop_name"][0] == .1 and s["bm25_vs_random_words_deleted"]["drop_control"][0] == 0
    assert x["sets"]["loc"]["main"]["hybrid"]["rest"]["est"] == .2 and s["bm25_reciprocal_rank"]["named"] == pytest.approx(.8 + .2 / 9, abs=1e-4)

def test_no_effect(tmp_path):
    # named and other issues are equally hard and the name does nothing
    c = []
    for i, r in enumerate(REPOS):
        h = 3 + i % 5
        for nm in (True, False): c += [(r, nm, 1, 1, h), (r, nm, 0, 0, 10 - h)]
    x = make(tmp_path, c); m = x["sets"]["loc"]["main"]["bm25"]
    assert m["gap"]["est"] == m["effect"]["est"] == m["rest"]["est"] == 0 and x["primary"]["reads_as"].startswith("covers 0")

def test_gap_is_all_name(tmp_path):
    # the whole gap comes from the name: named issues fall to the level of the others after deletion
    c = []
    for i, r in enumerate(REPOS):
        h = 3 + i % 3; c += [(r, True, 1, 1, h), (r, True, 1, 0, 3), (r, True, 0, 0, 7 - h), (r, False, 1, 1, h), (r, False, 0, 0, 10 - h)]
    x = make(tmp_path, c); m = x["sets"]["loc"]["main"]["bm25"]
    assert m["gap"]["est"] == m["effect"]["est"] == .3 and m["rest"]["est"] == 0 and x["primary"]["reads_as"].startswith("covers 0")

def test_missing_rankings_are_refused(tmp_path):
    make(tmp_path, [(r, n, 1, 1, 3) for r in REPOS for n in (True, False)]); f = tmp_path / "raw/loc/bm25.jsonl"
    f.write_text("".join(f.read_text().splitlines(True)[:-1]))
    with pytest.raises(AssertionError): analyze.main(["--raw", str(tmp_path / "raw"), "--out", str(tmp_path / "o"), "--sets", "loc", "--nb", "100"])

def test_all_gold_rule():
    assert analyze.hits({"gold_rank": {"a": 1, "b": 6}}) == (0.0, 1.0, 1.0) and analyze.hits({"gold_rank": {"a": 5, "b": 2}}) == (1.0, 1.0, .5) and analyze.hits({"gold_rank": {"a": None}}) == (0.0, 0.0, 0.0)

def test_cr2_equals_welch_like_case():
    # with one issue per cluster and a 0/1 predictor, CR2 is the unequal-variance t test: same standard error, Satterthwaite df
    rng = np.random.default_rng(0); y = rng.normal(size=30); x = np.arange(30) < 12; c = cr2(y, np.c_[np.ones(30), x], np.arange(30), np.array([0., 1.]))
    a, b = y[x], y[~x]; assert c["est"] == pytest.approx(a.mean() - b.mean()) and c["se"] == pytest.approx(np.sqrt(a.var(ddof=1) / 12 + b.var(ddof=1) / 18))
    m = cr2(y, np.ones((30, 1)), np.arange(30), np.array([1.])); assert m["df"] == pytest.approx(29) and m["se"] == pytest.approx(y.std(ddof=1) / 30 ** .5)

def test_within_repo_removes_repository_mix():
    # named issues sit in easy repositories, but inside each repository both groups are equal
    named, repo, y = [], [], []
    for i in range(10):
        k = 2 + 2 * (i % 2)                                   # of 8 issues per group, how many hit: 2 or 4... in easy repositories more issues are named
        for nm, n in ((True, 8 if i % 2 else 4), (False, 4 if i % 2 else 8)):
            for j in range(n): named.append(nm); repo.append(f"r{i}"); y.append(float(j < n * k / 8))
    named, repo, y = np.array(named), np.array(repo), np.array(y); assert parts(y, y, named)[2] > .05
    c = cr2_within(y, y, named, repo); assert c["est"] == pytest.approx(0, abs=1e-9)

def test_frame_result_and_narrow_sentence(tmp_path):
    c = []
    for r in REPOS: c += [(r, True, 1, 1, 7), (r, True, 1, 0, 1), (r, True, 0, 0, 2), (r, False, 1, 1, 5), (r, False, 0, 0, 5)]
    m = make(tmp_path, c)["sets"]["loc"]["main"]["bm25"]; assert m["rest_frame_deleted"]["est"] == .2 and m["rest_within_repo"]["est"] == .2 and m["repo_mix_part"] == 0
    n = lambda a, b: analyze.narrow({"rest": {"issue_ci": a, "primary_ci": b}})
    assert n([.1, .2], [-.1, .3]).startswith("Among") and "same reading" in n([.1, .2], [.1, .3]) and "same reading" in n([-.1, .2], [-.1, .3]) and "The primary reading stays" in n([-.1, .2], [.1, .3])
