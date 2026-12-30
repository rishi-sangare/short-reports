import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from canon import canon, has_op, op_right
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAME = [
    ("sym:RemovePod repo:^kubernetes$", "repo:^kubernetes$   sym:RemovePod"),
    ("(RemovePod or newPodNominator) repo:^kubernetes$", "repo:^kubernetes$ (newPodNominator or RemovePod)"),
    ("(RemovePod or newPodNominator)", "RemovePod or newPodNominator"),
    ("(RemovePod or newPodNominator) repo:^kubernetes$", "RemovePod|newPodNominator repo:^kubernetes$"),
    ("(RemovePod or newPodNominator) repo:^kubernetes$", '"RemovePod|newPodNominator" repo:^kubernetes$'),
    ("(RemovePod or newPodNominator) repo:^kubernetes$", "(RemovePod|newPodNominator) repo:^kubernetes$"),
    ("(sym:RemovePod or sym:newPodNominator)", "sym:RemovePod|newPodNominator"),
    ("(sym:RemovePod or sym:newPodNominator)", "sym:(RemovePod|newPodNominator)"),
    ("(sym:RemovePod or sym:newPodNominator)", "sym:newPodNominator or sym:RemovePod"),
    ("(RemovePod or newPodNominator or AddPod)", "(RemovePod or (AddPod or newPodNominator))"),
    ("RemovePod -file:_test\\.go$", "((RemovePod)) -f:_test\\.go$"),
    ("RemovePod -file:_test\\.go$", '-(file:_test\\.go$) "RemovePod"'),
    ("lang:go RemovePod", "RemovePod lang:Go"),
    ("lang:go RemovePod", "RemovePod lang:golang"),
    ("lang:typescript createServer", "lang:ts createServer"),
    ("type:file file:pod\\.go$ repo:^kubernetes$", "t:file f:pod\\.go$ r:^kubernetes$"),
    ("type:file file:pod\\.go$", "type:filename file:pod\\.go$"),
    ('"dst cannot be nil" -file:_test\\.go$', '-file:_test\\.go$ "dst cannot be nil"'),
]
DIFFERENT = [
    ("(RemovePod or newPodNominator) repo:^etcd$", "RemovePod or newPodNominator repo:^etcd$"),
    ("(RemovePod or newPodNominator)", "RemovePod newPodNominator"),
    ("(RemovePod or newPodNominator)", "(RemovePod OR newPodNominator)"),
    ("(RemovePod or newPodNominator)", "RemovePod"),
    ("(sym:RemovePod or sym:newPodNominator)", "(RemovePod or newPodNominator)"),
    ("(sym:RemovePod or sym:newPodNominator)", "(sym:RemovePod or newPodNominator)"),
    ("RemovePod -file:_test\\.go$", "RemovePod"),
    ("RemovePod -file:_test\\.go$", "RemovePod file:_test\\.go$"),
    ("lang:go createServer", "lang:typescript createServer"),
    ("lang:go RemovePod", "RemovePod"),
    ("RemovePod", "removepod"),
    ("sym:RemovePod", "RemovePod"),
    ("RemovePod repo:^cli$", "RemovePod repo:cli"),
    ("RemovePod", "content:RemovePod"),
    ('"dst cannot be nil"', "dst cannot be nil"),
    ("(unclosed", "(unclosed"[:-1]),
    ("RemovePod", ""),
    ("(A1 or B1)", "(A1 or )"),
]


def files(q):
    p = subprocess.run([os.path.expanduser("~/go/bin/zoekt"), "-index_dir", HERE + "/index/zoekt", "-r", "-l", "--", q],
                       capture_output=True, text=True)
    return p.returncode, frozenset(p.stdout.splitlines())


def test_same():
    for a, b in SAME:
        assert canon(a) == canon(b) and canon(a)[0] != "bad", (a, b)


def test_same_agrees_with_zoekt():
    for a, b in SAME:
        ra, rb = files(a), files(b)
        assert ra == rb and ra[0] == 0 and ra[1], (a, b, len(ra[1]), len(rb[1]))


def test_different():
    for a, b in DIFFERENT:
        assert canon(a) != canon(b), (a, b)


def test_gomethod_regex_kept():
    q = r'"func \\(\\w+ \\*?Command\\) Execute\\(" repo:^cobra$'
    assert canon(q) == canon(r'repo:^cobra$ "func \\(\\w+ \\*?Command\\) Execute\\("')
    assert ("term", r"func \(\w+ \*?Command\) Execute\(") in canon(q)[1]


def test_ops():
    g = canon("(A1 or B1) repo:^cli$")
    assert has_op(g, "or") and not has_op(g, "lang") and not has_op(g, "notest")
    assert op_right(canon("A1|B1 file:^x/"), g, "or")
    assert not op_right(canon("A1 or B1 repo:^cli$"), g, "or")      # wrong scope
    assert has_op(canon("A1 or B1 repo:^cli$"), "or")
    n = canon("A1 -file:_test\\.go$")
    assert has_op(n, "notest") and op_right(n, n, "notest")
    assert not op_right(canon("A1 -file:test"), n, "notest") and has_op(canon("A1 -file:test"), "notest")
    assert not has_op(canon("A1 file:_test\\.go$"), "notest")
    l = canon("lang:go A1")
    assert has_op(canon("lang:typescript A1"), "lang") and not op_right(canon("lang:typescript A1"), l, "lang")


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
