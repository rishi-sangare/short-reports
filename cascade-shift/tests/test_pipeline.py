"""Checks the parts around the model, with a stand-in for the model: resuming after a kill, the real Zoekt
scoring, and that score.py's output is what analyze.py reads. Needs index/ but no GPU.

    python tests/test_pipeline.py
"""
import json, os, random, socket, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
from common import DATA, FOLDS, KINDS, SYSTEM, read_jsonl, write_jsonl
from generate import predict

TEST, VALID = (read_jsonl(os.path.join(DATA, p + ".jsonl")) for p in ("test", "valid"))
GOLD = {r["nl"]: r["gold"] for r in TEST + VALID}


class Tok:
    def apply_chat_template(self, m, add_generation_prompt):
        assert m[0]["content"] == SYSTEM and add_generation_prompt
        return m[-1]["content"]

    def decode(self, t):
        return t[0] if t else ""


class Fake:
    """Answers with the gold query, a gold query without its last filter, broken syntax, or nothing."""
    tok = Tok()

    def __init__(self, hidden=None, die_after=None):
        self.hidden, self.left = hidden, die_after

    def batch(self, prompts):
        if self.left is not None:
            self.left -= 1
            if self.left < 0:
                raise KeyboardInterrupt
        out = []
        for nl in prompts:
            r = random.Random(nl + str(self.hidden))
            u, g = r.random(), GOLD[nl]
            pred = g if u < .85 else g.rsplit(" ", 1)[0] if u < .95 else '"func (' if u < .98 else ""
            out.append({"tokens": [pred] if pred else [], "logprobs": [-r.random()] if pred else [], "stop": "eos",
                        "stop_logprob": -0.01})
        return out


def port_open():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 6171)) == 0


def test_server_failures():
    import score
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(d + "/index")
        score.ROOT, score.RAW, old, score.Server.tries = d, d, (score.ROOT, score.RAW), 4
        try:
            with score.Server():
                raise AssertionError("an empty index must not pass")
        except RuntimeError as e:
            assert "did not start" in str(e)
        assert not port_open(), "a server was left behind"
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", 6171)); s.listen()
            try:
                with score.Server():
                    raise AssertionError("a busy port must not pass")
            except RuntimeError as e:
                assert "already answers" in str(e)
        score.ROOT, score.RAW = old
    print("ok  a failed start leaves no server behind, and a busy port is refused")


test_server_failures()
with tempfile.TemporaryDirectory() as d:
    a, b = d + "/a.jsonl", d + "/b.jsonl"
    predict(Fake(), TEST[:200], a)
    try:
        predict(Fake(die_after=3), TEST[:200], b)
    except KeyboardInterrupt:
        pass
    assert not os.path.exists(b) and len(read_jsonl(b + ".part")) == 96
    with open(b + ".part", "a") as f:
        f.write('{"rid": "cut off in the mid')
    predict(Fake(), TEST[:200], b)
    strip = lambda p: [{k: v for k, v in r.items() if k != "batch_sec"} for r in read_jsonl(p)]
    assert strip(a) == strip(b) and [r["rid"] for r in strip(a)] == [r["rid"] for r in TEST[:200]]
    print("ok  a killed run resumes and gives the same file")

    by = {r["rid"]: r for r in TEST}
    want = json.load(open(os.path.join(DATA, "big_requests.json")))
    for f in FOLDS:
        predict(Fake(f), TEST, f"{d}/small/{f}/test.jsonl")
        predict(Fake(f), VALID, f"{d}/small/{f}/valid.jsonl")
        if f != "all":
            predict(Fake("big" + f), [by[i] for i in want[f]], f"{d}/big/{f}/test.jsonl", batch=16)
    predict(Fake("all"), TEST, f"{d}/repeat/all.jsonl", max_batches=2)
    env = {**os.environ, "CASCADE_RAW": d}
    subprocess.run([sys.executable, ROOT + "/code/score.py"], env=env, check=True)
    s = {r["query"]: r for r in read_jsonl(d + "/search.jsonl")}
    assert s['"func (']["status"] == "invalid" and s[""]["status"] == "invalid"
    subprocess.run([sys.executable, ROOT + "/code/analyze.py", "--raw", d, "--out", d + "/out", "--boot", "50",
                    "--streams", "20"], check=True)
    r = json.load(open(d + "/out/results.json"))
    acc = r["gates"]["G3_small_model_works"]["accuracy_on_kinds_it_saw"]["files"]["all"]
    # every gold answer must count as right, and no empty or broken one may; an answer without its last filter
    # counts as right only when it happens to find the same files
    ans = read_jsonl(d + "/small/all/test.jsonl")
    lo = sum(x["pred"] == x["gold"] for x in ans) / len(ans)
    hi = sum(x["pred"] not in ("", '"func (') for x in ans) / len(ans)
    assert lo < acc < hi and abs(r["exploratory"]["accuracy_all_test_requests"]["exact"]["all"] - lo) < 1e-6 and all(g["pass"] for g in r["gates"].values()), r["gates"]
    mid = r["gates"]["G3_small_model_works"]["accuracy_on_kinds_it_saw"]["filters"]["all"]
    # every made-up wrong answer leaves out a filter, so asking for the filters too must catch some of them
    assert lo - 1e-6 <= mid < acc, (lo, mid, acc)
    print(f"ok  scoring and analysis run end to end ({lo:.3f} exact < {acc:.3f} same files < {hi:.3f} valid)")
    print(sorted(os.listdir(d + "/out/tables")))
