"""Tests on made-up answers with a known truth. No model, no real answer of the main run is read. About a minute, CPU.
The fake answers are planted for the real test items, so the truth is counted when they are planted."""
import contextlib, hashlib, io, shutil, tempfile
from rc import *
import extra, integrity, recompute

TEST = jl(ROOT + "/data/test.jsonl")
POOL = jl(ROOT + "/data/train_pool.jsonl")
UI = [i for i, t in enumerate(TEST) if GROUP[t["frame"]] == "unseen"]
done = []


def passed(text):
    done.append(text)
    print("pass  " + text, flush=True)


def same_meaning(q, rng):
    """Another way to write the same query."""
    parts, cur, depth, quo, esc = [], "", 0, False, False
    for ch in q:
        if ch == " " and not depth and not quo:
            parts.append(cur)
            cur = ""
            continue
        if not esc:
            quo ^= ch == '"'
            depth += (ch == "(") - (ch == ")") if not quo else 0
        esc = ch == "\\" and not esc
        cur += ch
    parts.append(cur)
    rng.shuffle(parts)
    out = []
    for p in parts:
        m = re.fullmatch(r"\((\w+) or (\w+)\)", p)
        if m and rng.random() < .5:
            p = f"{m.group(2)}|{m.group(1)}"
        elif p.startswith("repo:") and rng.random() < .3:
            p = "r:" + p[5:]
        elif p == "lang:go" and rng.random() < .3:
            p = "lang:golang"
        out.append(p)
    return " ".join(out)


def wrong(t, kind):
    """A wrong answer of a chosen kind: 1 other clause wrong, 2 operator wrong and rest right, 3 both, 'bad' broken."""
    q, op = t["query"], t["op"]
    if kind == "bad":
        return "(" + q
    if op is None or kind == 1:
        return q + " file:^zzz/"
    d = recompute.drop_op(q, op)
    return d if kind == 2 else d + " file:^zzz/"


def write(raw, name, ans):
    os.makedirs(raw + "/preds", exist_ok=True), os.makedirs(raw + "/meta", exist_ok=True)
    with open(f"{raw}/preds/{name}.jsonl", "w") as fh:
        for t, x in zip(TEST, ans):
            fh.write(json.dumps({"rid": t["rid"], "raw": x, "ms": 1.0}) + "\n")
    json.dump({"repair_slots": {}}, open(f"{raw}/meta/{name}.json", "w"))


def plant(raw, prob, seed=1):
    """prob(arm, dose, seed, item) -> chance of a right answer. Returns the truth: name -> kinds (0 = right)."""
    rng, truth = random.Random(seed), {}
    for n, (a, d, s) in [(rname(*r), r) for r in plan()] + [(b, ("base", 0, 0)) for b in BASES]:
        ks, ans = [], []
        for t in TEST:
            k = 0 if rng.random() < prob(a, d, s, t) else rng.choice([1, 2, 3, "bad"])
            x = same_meaning(t["query"], rng) if k == 0 else wrong(t, k)
            ans.append(rng.choice([x, x, x + "\nSome more words", "```\n" + x + "\n```", "`" + x + "`"]))
            ks.append(k)
        write(raw, n, ans)
        truth[n] = ks
    return truth


def slow_interval(d, frames):
    """The interval again in plain Python, to check the fast one."""
    S, N, tq = len(d), len(frames), 2.7764451051977987
    m = [sum(r) / N for r in d]
    var = sum((m[k] - m[k + 4]) ** 2 for k in range(4)) / 8 / S
    v1 = var
    for f in set(frames):
        k = [i for i in range(N) if frames[i] == f]
        sv = lambda x: sum((y - sum(x) / len(x)) ** 2 for y in x) / (len(x) - 1)
        w = (len(k) / N) ** 2 / len(k)
        var += w * sv([sum(d[s][i] for s in range(S)) / S for i in k])
        var -= w * sum(sv([d[s][i] - d[s + 4][i] for i in k]) / 2 for s in range(4)) / 4 / S
    D, h = sum(m) / S, tq * max(var, v1) ** .5
    return D, D - h, D + h


def run(raw):
    with contextlib.redirect_stdout(io.StringIO()):
        return recompute.compute(ROOT, raw)


def t_reader():
    import importlib.util
    s = importlib.util.spec_from_file_location("canon_frozen", ROOT + "/canon.py")
    C = importlib.util.module_from_spec(s)
    s.loader.exec_module(C)
    E = [("A repo:x", "repo:x A", 1), ("(Aa or Bb) repo:x", "Bb|Aa r:x", 1), ("Aa or Bb repo:x", "(Aa or Bb) repo:x", 0), ("Aa or Bb", "(Bb or Aa)", 1),
         ("sym:A|B", "(sym:B or sym:A)", 1), ("sym:(A|B)", "(sym:A or sym:B)", 1), ("lang:Go X", "X lang:golang", 1), ('"Foo"', "Foo", 1), ("Foo", "foo", 0),
         ("Aa OR Bb", "Aa or Bb", 0), ("Aa -file:_test\\.go$", "Aa", 0), ("((Aa or Bb))", "Aa or Bb", 1), ("repo:cli X", "repo:^cli$ X", 0), ("X X", "X", 1),
         ("(A", "(A", 0), ("t:filename f:x", "file:x type:file", 1), ("(A or (B or C))", "A|B|C", 1)]
    for a, b, w in E:
        assert (tree(a) is not None and tree(a) == tree(b)) == bool(w), (a, b)
    rng, n = random.Random(5), 0
    smoke = [r["raw"] for f in ("smoke-t60", "smoke-base-1.5b-8shot") for r in jl(f"{ROOT}/raw/smoke/{f}.jsonl")]
    gold = [t["query"] for t in TEST + POOL]
    bits = ["(", ")", '"', "|", " or ", " ", "-", "\\", "sym:", "repo:", "file:", "lang:go", "f:", "t:", "OR", "(?:", "Abc", ":"]
    for k in range(40000):
        q = rng.choice(gold + smoke)
        x = same_meaning(q, rng) if k % 3 == 0 and q.count('"') % 2 == 0 else q
        for _ in range(rng.randint(0, 3)):
            i = rng.randint(0, len(x))
            x = x[:i] + rng.choice(bits) + x[i + rng.randint(0, 3):]
        cq, cx = C.canon(q), C.canon(x)
        assert (tree(x) is None) == (cx[0] == "bad"), x
        assert (tree(q) is not None and tree(q) == tree(x)) == (cq[0] != "bad" and cq == cx), (q, x)
        n += cx[0] != "bad" and cq == cx
        if cx[0] != "bad":
            for o in OPS:
                assert C.has_op(cx, o) == uses(tree(x), o), (x, o)
    passed(f"my query reader and canon.py agree on 40,000 changed queries and smoke answers ({n} of them equal in meaning)")
    for t in TEST:
        for k in ([1, 2, 3, "bad"] if t["op"] else [1, "bad"]):
            r = score(wrong(t, k), t["query"], t["op"])
            assert not r["ok"] and r["valid"] == (k != "bad") and (not t["op"] or r["kind"] == {1: 1, 2: 2, 3: 3, "bad": 3}[k]), (t["query"], k, r)
            assert not t["op"] or k not in (2, 3) or r["missing"]
        assert score(same_meaning(t["query"], rng), t["query"], t["op"])["ok"], t["query"]
    r = score("AbcDef or GhiJkl repo:^cli$", "(AbcDef or GhiJkl) repo:^cli$", "or")
    assert r["kind"] == 3 and not r["missing"]
    passed("the four kinds are read right for every test item, and a top-level or with a repository counts as both wrong")


def t_strong(tmp):
    # truth: all operators move by the same amount, 0.80 against 0.50, zero runs never right on unseen frames
    p = lambda a, d, s, t: (.95 if t["op"] is None else 0 if a == "zero" else {"spread": .8, "one": .5, "base": .3}[a])
    raw = tmp + "/strong"
    truth = plant(raw, p)
    for s in range(4):
        n = rname("zero", 0, s)
        ks = [k if TEST[i]["op"] is None else 2 for i, k in enumerate(truth[n])]
        write(raw, n, [t["query"] if k == 0 else wrong(t, k) for t, k in zip(TEST, ks)])
        truth[n] = ks
    R, L = run(raw)
    d = [[int(truth[rname("spread", 40, s)][i] == 0) - int(truth[rname("one", 40, s)][i] == 0) for i in UI] for s in range(8)]
    fr = [TEST[i]["frame"] for i in UI]
    P = R["primary"]["exact"]
    assert np.allclose([P["pooled"][k] for k in ("diff", "lo", "hi")], slow_interval(d, fr))
    for o in OPS:
        k = [j for j, i in enumerate(UI) if TEST[i]["op"] == o]
        assert np.allclose([P[o][x] for x in ("diff", "lo", "hi")], slow_interval([[r[j] for j in k] for r in d], [fr[j] for j in k]))
    assert R["primary"]["verdict"]["outcome"] == "spread better" and P["pooled"]["lo"] < .3 < P["pooled"]["hi"] and R["primary"]["sign_flip_p"] == 2 / 256
    for key, v in R["kinds"].items():
        cell, o = key.split("/")
        a, dose = re.fullmatch(r"(\w+)-d(\d+)", cell).groups()
        names = [n for n in truth if n.startswith(cell + "-s")]
        c = collections.Counter({"bad": 3}.get(truth[n][i], truth[n][i]) for n in names for i in UI if TEST[i]["op"] == o)
        assert v["counts"] == [c[k] for k in range(4)], key
    for key, v in R["silent_drop"].items():
        cell, o = key.split("/")
        ks = [truth[n][i] for n in truth if n.startswith(cell + "-s") for i in UI if o in ("pooled", TEST[i]["op"])]
        assert v == {"missing": sum(k in (2, 3) for k in ks), "wrong": sum(k != 0 for k in ks)}
    for n, c in R["dose_curve"].items():
        for s, x in enumerate(c["seeds"]):
            assert abs(x - np.mean([truth[f"{n}-s{s}"][i] == 0 for i in UI])) < 1e-12
    assert not R["gates"]["gate2_failed"] and R["gates"]["gate1"]["passed"]
    assert not R["reader_check"]["exact_disagreements"] and not R["reader_check"]["operator_disagreements"] and R["reader_check"]["answers_changed_by_strict_first_line"] > 0
    assert abs(R["sensitivity"]["scored with the frozen canon.py"]["diff"] - P["pooled"]["diff"]) < 1e-12
    passed(f"strong effect (true +30): found {row(P['pooled'])}, every count equals the planted truth, interval equals a slow second version")
    X, _ = extra.compute(ROOT, raw)
    assert X["mark"] == extra.TITLE and sum(X["wrong_kinds"]["one-d40/or"]) == sum(truth[rname("one", 40, s)][i] != 0 for s in range(8) for i in UI if TEST[i]["op"] == "or")
    b = np.mean([X["by_seed"][s]["pooled"][0] for s in range(8)])
    assert abs(b - P["pooled"]["diff"]) < 1e-12
    passed("extra.py: marked as not planned, seed rows average to the primary difference, kinds of wrong answer add up")
    # file sets
    qs = {t["query"] for t in TEST} | {recompute.drop_op(t["query"], t["op"]) for t in TEST if t["op"]}
    qs |= {answer(r["raw"]) for n in recompute.all_names() for r in jl(f"{raw}/preds/{n}.jsonl")}
    json.dump({q: [tree(q) is not None, 1, "same" if "lang:" in q or q.startswith("type:file") else hashlib.sha1(repr(sorted(map(repr, walk(tree(q)))) if tree(q) else q).encode()).hexdigest()] for q in qs}, open(raw + "/filesets.json", "w"))
    R2, _ = run(raw)
    assert R2["same_files"]["blind_or"] == {"same": 0, "checked": 90, "no_entry": 0} and R2["same_files"]["blind_lang"]["checked"] == 90 and R2["same_files"]["blind_lang"]["same"] == 30
    assert R2["silent_drop"] == R["silent_drop"]
    passed("file set part reads a made-up filesets.json right")
    return raw


def t_known_and_carry(tmp):
    # an operator that was already known; and a gain from one helpful frame only
    p = lambda a, d, s, t: .95 if t["op"] is None else .9 if t["op"] == "notest" else 0 if a == "zero" else .9 if a == "spread" or (t["op"] and a == "one" and one_frame(t["op"], s) == extra.closest()[t["op"]][0]) else .3
    raw = tmp + "/carry"
    plant(raw, p, 3)
    R, _ = run(raw)
    X, _ = extra.compute(ROOT, raw)
    assert "notest" in R["gates"]["gate2_failed"]
    c = X["closest_frame"]["mean_of_operators"]
    assert abs(c["spread_minus_closest"]) < .05 and c["spread_minus_others"] > .3, c
    passed(f"a gain planted in the closest repair frame only is seen: spread minus closest {100 * c['spread_minus_closest']:+.1f}, minus the others {100 * c['spread_minus_others']:+.1f}")
    passed("an operator that was known before repair fails gate 2")


def t_no_effect(tmp):
    raw = tmp + "/none"
    plant(raw, lambda a, d, s, t: .6, 4)
    R, _ = run(raw)
    assert R["primary"]["verdict"]["outcome"] not in ("spread better", "one frame better", "floor or ceiling"), R["primary"]["verdict"]
    passed(f"no effect: {row(R['primary']['exact']['pooled'])}, outcome '{R['primary']['verdict']['outcome']}'")
    # many made-up experiments, straight to the interval. The truth is the mean over the four combinations drawn, as in the plan
    rng = np.random.default_rng(7)
    fr = np.repeat(np.arange(9), 30)
    grid = np.linspace(-12, 12, 481)
    print("      shift, source-frame sd, run sd (logits) | interval misses the truth, names the wrong arm, half width")
    for shift, fsd, rsd in ((0, 0, .5), (0, .75, .5), (0, 1.5, .5), (0, 0, 1), (0, 1.5, 1), (.5, 0, .5), (.5, .75, 1)):
        nodes = rng.normal(0, math.hypot(1, rsd), 20000)
        curve = np.array([(1 / (1 + np.exp(-(nodes + g)))).mean() for g in grid])
        level = lambda x: np.interp(x, grid, curve)
        miss = bad = hw = 0
        for _ in range(1000):
            item = rng.normal(0, 1, 270)
            src = rng.normal(0, fsd, (4, 3))
            truth = level(shift) - level(src).mean()
            la = item + shift + np.repeat(rng.normal(0, rsd, (8, 3)), 90, 1)
            lb = item + np.repeat(np.tile(src, (2, 1)) + rng.normal(0, rsd, (8, 3)), 90, 1)
            d = (rng.random((8, 270)) < 1 / (1 + np.exp(-la))).astype(int) - (rng.random((8, 270)) < 1 / (1 + np.exp(-lb))).astype(int)
            r = interval(d, fr)
            miss += not r["lo"] <= truth <= r["hi"]
            bad += (r["lo"] > 0 and truth <= 0.001) or (r["hi"] < 0 and truth >= -0.001)
            hw += r["half"]
        print(f"      {shift:.1f} {fsd:4.2f} {rsd:.1f} | {miss / 1000:.3f}  {bad / 1000:.3f}  {hw / 1000:.3f}")
        assert miss / 1000 < .07 and bad / 1000 < .07
    passed("7 settings, 1,000 made-up experiments each: the 95% interval misses the truth in under 7% of them")


def t_outcomes():
    r = lambda lo, hi: {"lo": lo, "hi": hi, "diff": (lo + hi) / 2}
    mid = {o: .5 for o in OPS}
    v = lambda pool, ops, a=.5, b=.5, oa=mid, ob=mid: verdict(pool, dict(zip(OPS, ops)), a, b, oa, ob)["outcome"]
    wide, thin = r(-.15, .1), r(-.05, .05)
    assert v(r(.01, .2), [wide] * 3) == "spread better" and v(r(-.2, -.01), [wide] * 3) == "one frame better"
    assert v(thin, [thin] * 3) == "no difference of 10 points" and v(thin, [wide, thin, thin]) == "pooled average small, operators differ or not settled"
    assert v(r(-.02, .11), [thin] * 3) == "inconclusive" and v(r(.01, .02), [thin] * 3, .96, .97) == "floor or ceiling" and v(r(-.01, .02), [thin] * 3, .02, .04) == "floor or ceiling"
    hi = {"or": .5, "notest": .99, "lang": .97}
    assert v(thin, [thin, wide, wide], .8, .8, hi, hi) == "no difference of 10 points"
    allst = {"or": .01, "notest": .99, "lang": .97}
    assert v(r(.01, .02), [thin] * 3, .66, .65, allst, allst) == "floor or ceiling"
    z = interval(np.zeros((8, 90)), ["a"] * 90)
    assert z["lo"] == z["hi"] == 0 and z["p"] == 1
    assert sign_flip([1] * 8) == 2 / 256 and sign_flip([0] * 8) == 1
    passed("all six outcomes of the plan, in its order, with stuck operators")


def t_missing(tmp, good):
    raw = tmp + "/missing"
    shutil.copytree(good, raw)
    os.remove(raw + "/preds/one-d40-s5.jsonl")
    x = open(raw + "/preds/spread-d12-s1.jsonl").readlines()
    open(raw + "/preds/spread-d12-s1.jsonl", "w").writelines(x[:-7])
    x = open(raw + "/preds/zero-d0-s2.jsonl").readlines()
    open(raw + "/preds/zero-d0-s2.jsonl", "w").writelines(x[:-1] + x[:1])
    os.remove(raw + "/meta/base-7b-8shot.json")
    for f in (recompute.compute, extra.compute):
        b = io.StringIO()
        try:
            with contextlib.redirect_stdout(b):
                f(ROOT, raw)
            raise AssertionError("did not stop")
        except SystemExit as e:
            assert e.code == 2
        t = b.getvalue()
        assert "Not ready: 4 of 30" in t and all(s in t for s in ("one-d40-s5: no answers yet", "spread-d12-s1: 473 rows, not 480", "zero-d0-s2: repeated rows", "base-7b-8shot: answers but no settings file")), t
    passed("missing, cut-off, doubled runs: polite stop with exit code 2, nothing scored")


def fake_integrity(tmp, good):
    """Full fake settings files, then one fault at a time."""
    raw = tmp + "/integ"
    shutil.copytree(good, raw)
    streams = None
    with contextlib.redirect_stdout(io.StringIO()):
        streams = integrity.check_schedule(POOL)
    tsha = integrity.sha(ROOT + "/data/test.jsonl")
    for k, (a, d, s) in enumerate(plan()):
        n = rname(a, d, s)
        rep = {o: [r["rid"] for r in streams[n] if r["op"] == o] for o in OPS}
        json.dump({"kind": "train", "name": n, "started": f"2026-12-30 {k // 60:02d}:{k % 60:02d}:00", "mlx": "0", "test_sha": tsha, "run": {"arm": a, "dose": d, "seed": s, "name": n},
                   "model": "mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16", "steps": 250, "batch": 8, "lr": 1e-4, "layers": 16, "lora": {"rank": 16, "scale": 20.0, "dropout": .05},
                   "stream_sha": hashlib.sha256("\n".join(r["rid"] for r in streams[n]).encode()).hexdigest(), "repair_slots": {o: len(v) for o, v in rep.items()},
                   "repair_examples_seen": {o: len(set(v)) for o, v in rep.items()}, "repair_rids": sorted({x for v in rep.values() for x in v}), "loss": [{"iteration": 250.0}], "adapter_sha": n},
                  open(f"{raw}/meta/{n}.json", "w"))
    pool = {r["rid"]: r["frame"] for r in POOL}
    shots = [next(x for x in pool if pool[x] == f) for f in ("or_repo", "or_dir_repo", "nt_err", "nt_term_repo", "la_sym", "la_term", "old_term_dir", "old_sym_repo")]
    for b, m in zip(BASES, list(integrity.REV)[::-1]):
        json.dump({"kind": "base", "model": m, "shots": shots, "test_sha": tsha}, open(f"{raw}/meta/{b}.json", "w"))
    root = tmp + "/root"  # copy without adapters, so that fake weights are not compared with real ones
    os.makedirs(root)
    shutil.copytree(ROOT + "/data", root + "/data")
    for f in list(json.load(open(ROOT + "/data/MANIFEST.json"))["sha256"]) + ["PROTOCOL.md"]:
        if "/" not in f:
            shutil.copy(f"{ROOT}/{f}", root)

    def check():
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            c = integrity.main(["--root", root, "--raw", raw])
        return c, list(integrity.fails)
    c, f = check()
    assert c == 0, f

    def fault(path, change, words):
        old = open(path).read()
        open(path, "w").write(change(old))
        c, f = check()
        open(path, "w").write(old)
        assert c == 1 and any(words in x for x in f), (path, c, f)

    def setm(**k):
        return lambda t: json.dumps({**json.loads(t), **k})
    fault(raw + "/meta/one-d40-s3.json", setm(stream_sha="x"), "one-d40-s3")
    fault(raw + "/meta/one-d40-s3.json", setm(test_sha="x"), "one-d40-s3")
    fault(raw + "/meta/one-d40-s3.json", setm(steps=240), "one-d40-s3")
    fault(raw + "/meta/one-d40-s3.json", setm(adapter_sha="spread-d40-s3"), "own weights")
    fault(raw + "/preds/spread-d40-s2.jsonl", lambda t: "\n".join(t.splitlines()[1::-1] + t.splitlines()[2:]) + "\n", "spread-d40-s2")
    fault(raw + "/preds/spread-d40-s2.jsonl", lambda t: "\n".join(t.splitlines()[:-1] + t.splitlines()[:1]) + "\n", "repeated rows")
    fault(root + "/data/requests_raw.jsonl", lambda t: t + t.splitlines()[2016] + "\n", "doubled")
    fault(root + "/data/requests_raw.jsonl", lambda t: "\n".join(t.splitlines()[:2016] + t.splitlines()[2048:]) + "\n", "accept and reject counts")
    fault(root + "/data/test.jsonl", lambda t: t.replace("find", "look for", 1), "data/test.jsonl unchanged")
    fault(root + "/data/train_pool.jsonl", lambda t: t + "\n".join(open(root + "/data/test.jsonl").read().splitlines()[-1:]) + "\n", "no unseen frame in the training pool")
    fault(raw + "/preds/zero-d0-s0.jsonl", lambda t: "\n".join(json.dumps({**json.loads(x), "raw": "nothing"}) for x in t.splitlines()) + "\n", "gate 1")
    assert check()[0] == 0
    passed("integrity.py: a clean fake study passes, and 11 planted faults are each caught")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="recheck-")
    try:
        t_reader()
        t_outcomes()
        good = t_strong(tmp)
        t_known_and_carry(tmp)
        t_no_effect(tmp)
        t_missing(tmp, good)
        fake_integrity(tmp, good)
    finally:
        shutil.rmtree(tmp)
    print(f"ALL {len(done)} TESTS PASS")
