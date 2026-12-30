"""Checks of the data and the runs. Scores nothing until all 28 runs and 2 baselines are there; then it also checks gates 1 and 2.
  python integrity.py [--root DIR] [--raw DIR] [--zoekt N]
Exit code: 0 all good, 1 a check failed, 2 good so far but runs are missing."""
import argparse, hashlib, subprocess
from rc import *

REV = {"mlx-community/Qwen2.5-7B-Instruct-4bit": "c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed",
       "mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16": "7bbfcac4ac726229801bc0fa6eac1abaf1918f93"}
PAUSE_COMMIT, PAUSE_ROWS, SEED0, WB = "6f079c6", 2016, 20261230, 32
fails, notes = [], []


def ok(good, text, detail=""):
    print(("  ok    " if good else "  FAIL  ") + text + (f": {detail}" if detail and not good else ""))
    if not good:
        fails.append(text)
    return good


def note(text):
    notes.append(text)
    print("  note  " + text)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------- my own version of the schedule, from the rules of the plan ----------
def shuffled_pools(rows):
    p = {}
    for r in rows:
        p.setdefault(r["frame"], []).append(r)
    for f in p:
        random.Random("pool " + f).shuffle(p[f])
    return p


def repair_for(p, arm, dose, seed, op):
    if arm == "zero":
        return []
    if arm == "one":
        rows, start = p[one_frame(op, seed)], 40 if seed >= 4 else 0
        return rows[start:start + dose]
    out, share = [], dose // 4
    per = []
    for f in REPAIR[op]:
        later = 20 + 30 * (seed % 2)
        per.append((p[f][10 * seed:10 * seed + 10] + p[f][later:later + 30])[:share])
    for k in range(share):
        out += [x[k] for x in per]
    return out


def stream_for(p, arm, dose, seed, steps=250):
    table = [r for f in OLD for r in p[f]]
    nbase = len(table)
    for op in OPS:
        table += repair_for(p, arm, dose, seed, op)
    rng, order = random.Random(f"order {dose} {seed}"), []
    while len(order) < 8 * steps:
        turn = list(range(len(table)))
        rng.shuffle(turn)
        order += turn
    order = order[:8 * steps]
    return [table[i] for i in order], [i if i < nbase else None for i in order]


def shape(q):
    """Skeleton of a query: which kinds of clauses it has. Names are left out."""
    def kind(n):
        if n[0] in ("and", "or"):
            return (n[0], tuple(sorted(map(str, map(kind, n[1])))))
        if n[0] == "not":
            return ("not", kind(n[1]))
        if n[0] == "file":
            return ("file", "test" if "_test" in n[1] else "dir" if n[1].startswith("^") else "name")
        if n[0] == "term":
            return ("term", "method" if n[1].startswith("func \\(") else "name" if re.fullmatch(r"\w+", n[1]) else "text")
        return (n[0],)
    return kind(tree(q))


def check_files(root):
    print("1. Frozen files")
    man = json.load(open(root + "/data/MANIFEST.json"))
    for part, hard in (("sha256", True), ("recorded_not_enforced", False)):
        for f, h in man[part].items():
            same = os.path.exists(f"{root}/{f}") and sha(f"{root}/{f}") == h
            if hard or f == "PROTOCOL.md":
                ok(same, f"{f} unchanged since the freeze")
            elif not same:
                note(f"{f} changed after the freeze (recorded, not enforced)")
    ok(man["partial"] is False, "manifest is of the full freeze")
    return man


def check_requests(root, man, qs):
    print("2. Requests and the pause")
    p = root + "/data/requests_raw.jsonl"
    raw = jl(p)
    c = collections.Counter((r["id"], r["attempt"]) for r in raw)
    ok(max(c.values()) == 1, "no request row is doubled", str([k for k, v in c.items() if v > 1][:5]))
    c = collections.Counter(r["raw"] for r in raw)
    if max(c.values()) > 1:
        note(f"{sum(v > 1 for v in c.values())} raw texts occur more than once")
    known = {q["id"] for q in qs}
    ok(all(r["id"] in known for r in raw), "every request row belongs to a gold query")
    ok(max(r["attempt"] for r in raw) <= 3, "at most 4 attempts for a query")
    starts, good, i = [], True, 0
    while i < len(raw):
        j = i
        while j < len(raw) and raw[j]["seed"] == raw[i]["seed"]:
            j += 1
        good &= raw[i]["seed"] == SEED0 + i and j - i <= WB
        starts.append(i)
        i = j
    ok(good, "writer seeds: each batch of at most 32 rows has seed 20261230 + number of rows before it")
    ok(PAUSE_ROWS in starts, f"a new batch starts at row {PAUSE_ROWS}, where the step was stopped")
    ok(len(raw) > PAUSE_ROWS, "rows were added after the stop")
    before, after = {r["id"] for r in raw[:PAUSE_ROWS]}, {r["id"] for r in raw[PAUSE_ROWS:]}
    ok(all(r["attempt"] > 0 for r in raw[PAUSE_ROWS:] if r["id"] in before), "no query was asked again as a first try after the stop")
    g = subprocess.run(["git", "-C", ROOT, "show", f"{PAUSE_COMMIT}:./data/requests_raw.jsonl"], capture_output=True)
    if g.returncode == 0:
        head = b"".join(open(p, "rb").readlines()[:PAUSE_ROWS])
        ok(g.stdout == head, f"the first {PAUSE_ROWS} rows are byte for byte those saved in git at the pause ({PAUSE_COMMIT})")
    else:
        note("git copy of the pause not found, first rows not compared")
    print(f"        {len(raw)} rows, {len(before)} queries before the stop, {len(after)} after")
    return raw


LABEL = re.compile(r"^(a |the )?(short|natural|longer|question)[^:\"]{0,40}:\s*", re.I)


def check_build(root, qs, raw, pool, test, man):
    """Builds the pool and the test set again from the raw requests, with my own code. Only frames.check is taken from the study."""
    print("3. Data built again from the raw requests")
    import importlib.util
    s = importlib.util.spec_from_file_location("frames_frozen", root + "/frames.py")
    fr = importlib.util.module_from_spec(s)
    s.loader.exec_module(fr)
    byid, got, tally = {q["id"]: q for q in qs}, {}, collections.Counter()
    for r in raw:
        q = byid[r["id"]]
        for line in r["raw"].splitlines():
            m = re.match(r"\s*([12])[.)]\s*(.+)", line)
            t = LABEL.sub("", m.group(2).strip()).strip() if m else ""
            if len(t) > 1 and t[0] == t[-1] == '"' and t.count('"') == 2:
                t = t[1:-1].strip()
            if m:
                why = fr.check(t, q["frame"], q["facts"])
                tally[q["frame"], why or "ok"] += 1
                if not why:
                    got.setdefault(r["id"], {}).setdefault("short" if m.group(1) == "1" else "long", t)
    ok({k: v for f in man["request_checks"] for k, v in (((f, w), n) for w, n in man["request_checks"][f].items())} == dict(tally),
       "accept and reject counts equal the manifest, so all rows before and after the stop were read once")
    want = {f: 250 for f in OLD}
    big = {one_frame(o, s) for o in OPS for s in (0, 1)}
    want.update({f: 160 if f in big else 80 for o in OPS for f in REPAIR[o]})
    texts, new, spare = set(), {"train": [], "test": []}, 0
    # cell order as in the study: old shapes, then per operator repair and unseen; training first
    order = OLD + [f for o in OPS for f in REPAIR[o] + UNSEEN[o]]
    for side in ("train", "test"):
        for f in order:
            n = want.get(f) if side == "train" else N_TEST[GROUP[f]]
            if not n:
                continue
            cand, k = [], 0
            for q in qs:
                g = got.get(q["id"], {}) if q["frame"] == f and q["side"] == side else {}
                if not g:
                    continue
                if f in OLD and side == "train":
                    cand += [(q, st_, g[st_]) for st_ in ("short", "long") if st_ in g]
                else:
                    st_ = ("short", "long")[k % 2]
                    st_ = st_ if st_ in g else ("short" if "short" in g else "long")
                    cand.append((q, st_, g[st_]))
                    k += 1
            rows = []
            for q, st_, t in cand:
                if len(rows) < n and t.lower() not in texts:
                    texts.add(t.lower())
                    rows.append((f"{q['id']}-{st_}", t, q["query"]))
            spare += len(cand) - len(rows)
            new[side] += rows
    for side, have in (("train", pool), ("test", test)):
        ok(new[side] == [(r["rid"], r["request"], r["query"]) for r in have], f"{side} rows equal my own build, same rows, same order, same text",
           f"mine {len(new[side])}, file {len(have)}, first difference {next((a[0] for a, b in zip(new[side], have) if a != (b['rid'], b['request'], b['query'])), '-')}")
    used = {r["id"] for r in pool + test}
    late = {r["id"] for r in raw[PAUSE_ROWS:]}
    print(f"        used queries: {len(used)}, of them {len(used & late)} written after the stop; {spare} accepted requests left over")


def check_data(root, qs, pool, test):
    print("4. Pool and test set")
    c = collections.Counter(r["frame"] for r in test)
    ok(c == {f: N_TEST[g] for f, g in GROUP.items()}, "test: 15 for each old shape, 10 for each repair frame, 30 for each unseen frame, 480 in all")
    ok(len({r["id"] for r in test}) == 480 and len({tree(r["query"]) for r in test}) == 480, "each test item is a different query")
    ok(len({r["rid"] for r in pool + test}) == len(pool) + len(test), "no repeated row id")
    ok(not {r["frame"] for r in pool} & {f for o in OPS for f in UNSEEN[o]}, "no unseen frame in the training pool")
    un = {shape(r["query"]) for r in test if GROUP[r["frame"]] == "unseen"}
    ok(not un & {shape(r["query"]) for r in pool}, "no training query has the skeleton of an unseen frame, whatever its label")
    ok(not {tree(r["query"]) for r in pool} & {tree(r["query"]) for r in test}, "no test query is a training query")
    text = "\n".join((r["request"] + "\n" + r["query"].replace("\\", "")).lower() for r in pool)
    words = set(re.findall(r"[a-z0-9_]+", text))
    leak = []
    for r in test:
        f = r["facts"]
        for k in f.get("names", []) + [f[x] for x in ("error", "method", "receiver", "file") if x in f]:
            k = k.lower()
            if (k in words) if re.fullmatch(r"\w+", k) else re.search(r"(?<![a-z0-9_])" + re.escape(k) + r"(?![a-z0-9_])", text):
                leak.append((r["rid"], k))
    ok(not leak, "no name, error text or file name of a test item occurs in the training text", str(leak[:3]))
    bad = []
    for r in pool + test:
        t = tree(r["query"])
        if t is None or any(uses(t, o) != (r["op"] == o) for o in OPS) or r["op"] != OP_OF.get(r["frame"]):
            bad.append(r["rid"])
    ok(not bad, "each gold query uses exactly the operator of its frame, never two", str(bad[:3]))
    g = {q["id"]: q for q in qs}
    ok(all(g[r["id"]]["query"] == r["query"] and 1 <= g[r["id"]]["n_files"] <= 200 for r in pool + test), "gold queries unchanged and 1 to 200 files each")
    ok(all(r["side"] == "train" for r in (g[x["id"]] for x in pool)) and all(g[x["id"]]["side"] == "test" for x in test), "names of the test side only in the test set")


def check_schedule(pool):
    """The rules in the plan, on my own version of the 28 tables. Returns run name -> stream."""
    print("5. The 28 planned runs, my own schedule against the rules of the plan")
    p, out, reps, base = shuffled_pools(pool), {}, {}, {}
    pl = plan()
    ok(len(pl) == len(set(pl)) == 28 and collections.Counter((a, d) for a, d, _ in pl) == {("zero", 0): 4, ("spread", 40): 8, ("one", 40): 8,
       ("spread", 12): 2, ("one", 12): 2, ("spread", 160): 2, ("one", 160): 2}, "28 runs: zero 4 seeds, dose 40 8 seeds an arm, doses 12 and 160 2 seeds an arm")
    good = collections.defaultdict(lambda: True)
    for a, d, s in pl:
        n = rname(a, d, s)
        out[n], base[n] = stream_for(p, a, d, s)
        reps[a, d, s] = {o: repair_for(p, a, d, s, o) for o in OPS}
        good["2,000 rows a run"] &= len(out[n]) == 2000
        for o in OPS:
            r = reps[a, d, s][o]
            fr = collections.Counter(x["frame"] for x in r)
            good["repair examples per operator equal the dose and are different queries"] &= len(r) == d == len({x["id"] for x in r})
            if a == "spread":
                good["spread arm: a quarter from each of the four frames"] &= fr == {f: d // 4 for f in REPAIR[o]}
            if a == "one":
                good["one-frame arm: one frame, turning with the seed"] &= fr == {one_frame(o, s): d}
        good["no unseen frame in any run"] &= not any(GROUP[x["frame"]] == "unseen" for x in out[n])
    for d, ss in ((12, 2), (40, 8), (160, 2)):
        for s in range(ss):
            good["the two arms of a seed have the same base rows in the same places"] &= base[rname("spread", d, s)] == base[rname("one", d, s)]
    ids = lambda a, d, s, o: {x["rid"] for x in reps[a, d, s][o]}
    for a in ("spread", "one"):
        for s in (0, 1):
            for o in OPS:
                good["smaller doses are inside larger doses"] &= ids(a, 12, s, o) < ids(a, 40, s, o) < ids(a, 160, s, o)
    for o in OPS:
        u = [set().union(*[ids(a, 40, s, o) for s in range(8)]) for a in ("spread", "one")]
        good["over 8 seeds both arms use the same 320 examples per operator"] &= u[0] == u[1] and len(u[0]) == 320
        good["each frame twice over seeds 0 to 7, seeds 4 to 7 repeat 0 to 3"] &= all(one_frame(o, s) == one_frame(o, s + 4) for s in range(4)) and len({one_frame(o, s) for s in range(4)}) == 4
    for k, v in good.items():
        ok(v, k)
    return out


def check_runs(root, raw, test, streams, partial_names):
    print("6. Finished runs against their settings files")
    want = [r["rid"] for r in test]
    tsha, sums, starts, mlx = sha(root + "/data/test.jsonl"), {}, [], set()
    for a, d, s in plan():
        n = rname(a, d, s)
        if n in partial_names:
            continue
        m, st_ = json.load(open(f"{raw}/meta/{n}.json")), streams[n]
        e = []
        chk = lambda c, t: None if c else e.append(t)
        chk(m["run"] == {"arm": a, "dose": d, "seed": s, "name": n} and m["name"] == n and m["kind"] == "train", "arm, dose, seed or name")
        chk(m["model"] == "mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16", "model " + str(m["model"]))
        chk((m["steps"], m["batch"], m["lr"], m["layers"]) == (250, 8, 1e-4, 16) and m["lora"] == {"rank": 16, "scale": 20.0, "dropout": 0.05}, "settings")
        chk(m["test_sha"] == tsha, "another test set")
        chk(m["stream_sha"] == hashlib.sha256("\n".join(r["rid"] for r in st_).encode()).hexdigest(), "training rows or their order differ from my schedule")
        rep = {o: [r["rid"] for r in st_ if r["op"] == o] for o in OPS}
        chk(m["repair_slots"] == {o: len(v) for o, v in rep.items()}, "repair slots")
        chk(m["repair_examples_seen"] == {o: len(set(v)) for o, v in rep.items()}, "repair examples seen")
        chk(sorted(m["repair_rids"]) == sorted({x for v in rep.values() for x in v}), "list of repair rows")
        chk(m["loss"][-1]["iteration"] == 250, "did not reach step 250")
        got = [r["rid"] for r in jl(f"{raw}/preds/{n}.jsonl")]
        chk(got == want, "answers not in the order of the test set")
        ap = f"{root}/adapters/{n}/adapters.safetensors"
        if os.path.exists(ap):
            chk(sha(ap) == m["adapter_sha"], "adapter file is not the one in the settings file")
        sums[n] = m["adapter_sha"]
        starts.append((m["started"], n))
        mlx.add(m["mlx"])
        ok(not e, f"{n}: seed, settings, 2,000 training rows and order, 480 answers", "; ".join(e))
    ok(len(set(sums.values())) == len(sums), "every run has its own weights")
    ok(starts == sorted(starts), "runs were done in the planned order")
    ok(len(mlx) <= 1, "one version of mlx", str(mlx))
    pool = {r["rid"]: r for r in jl(root + "/data/train_pool.jsonl")}
    for b in BASES:
        if b in partial_names:
            continue
        m = json.load(open(f"{raw}/meta/{b}.json"))
        fr = collections.Counter(pool[x]["op"] for x in m["shots"] if x in pool)
        ok(fr == {None: 2, "or": 2, "notest": 2, "lang": 2} and len({pool[x]["frame"] for x in m["shots"]}) == 8, f"{b}: 8 examples, 2 per operator from two frames, 2 old shapes, all from the pool")
        ok(m["model"] == {"base-1.5b-8shot": list(REV)[1], "base-7b-8shot": list(REV)[0]}[b] and m["test_sha"] == tsha
           and [r["rid"] for r in jl(f"{raw}/preds/{b}.jsonl")] == want, f"{b}: model, test set and order")
    if len([b for b in BASES if b not in partial_names]) == 2:
        s = [json.load(open(f"{raw}/meta/{b}.json"))["shots"] for b in BASES]
        ok(s[0] == s[1], "both baselines saw the same 8 examples")
    extra = {f[:-6] for f in os.listdir(raw + "/preds") if f.endswith(".jsonl")} - set(all_names()) if os.path.isdir(raw + "/preds") else set()
    ok(not extra, "no run outside the plan", str(sorted(extra)))
    ok(not os.path.exists(raw + "/config.json"), "the fallback setting was not used")
    if os.path.exists(raw + "/retries.log"):
        note("some model steps crashed and were run again, the paper must say so:\n" + open(raw + "/retries.log").read())


def check_models():
    print("7. Models on disk (the settings files name no revision, so this is the copy on disk now)")
    hub = os.path.expanduser(os.environ.get("HF_HOME", "~/.cache/huggingface")) + "/hub"
    for m, rev in REV.items():
        d = f"{hub}/models--" + m.replace("/", "--")
        snaps = os.listdir(d + "/snapshots") if os.path.isdir(d + "/snapshots") else []
        ok(snaps == [rev] and open(d + "/refs/main").read().strip() == rev, f"{m} at {rev[:12]}, the only copy", str(snaps))


def check_gates(raw, test):
    print("8. Gates 1 and 2")
    z = load_scores(raw, test, [rname("zero", 0, s) for s in range(4)])
    old = [i for i, t in enumerate(test) if GROUP[t["frame"]] == "old"]
    n = sum(z["zero-d0-s0"][i]["ok"] for i in old)
    ok(n / 90 >= 0.80 - 1e-12, f"gate 1: {n} of 90 old shapes right in the first run, mark 80%")
    gp = raw + "/gate.json"
    saved = json.load(open(gp)) if os.path.exists(gp) else None
    if saved:
        ok(abs(saved["old_shape_exact"] - n / 90) < 1e-9 and saved["passed"], "gate 1 equals the saved gate file")
    for o in OPS:
        idx = [i for i, t in enumerate(test) if GROUP[t["frame"]] == "unseen" and t["op"] == o]
        v = [np.mean([z[k][i]["op_ok"] for i in idx]) for k in z]
        ok(np.mean(v) <= 0.30, f"gate 2, {o}: operator clause right on {100 * np.mean(v):.1f}% without repair, mark 30%")
        if saved:
            ok(abs(saved["gate2_seed0"][o]["operator_clause_right"] - v[0]) < 1e-9, f"gate 2, {o}: first run equals the saved gate file")


def check_zoekt(root, qs, test, n):
    print(f"9. {n} gold queries run again with the search tool")
    g = {q["id"]: q["n_files"] for q in qs}
    for r in random.Random(1).sample(test, n):
        p = subprocess.run([os.path.expanduser("~/go/bin/zoekt"), "-index_dir", root + "/index/zoekt", "-r", "-l", "--", r["query"]], capture_output=True, text=True, timeout=120)
        ok(p.returncode == 0 and len(set(p.stdout.splitlines())) == g[r["id"]], f"{r['rid']}: {g[r['id']]} files")


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--root", default=ROOT)
    a.add_argument("--raw")
    a.add_argument("--zoekt", type=int, default=0)
    a = a.parse_args(argv)
    raw = a.raw or a.root + "/raw"
    fails.clear(), notes.clear()
    D = lambda f: jl(f"{a.root}/data/{f}.jsonl")
    qs, pool, test = D("queries"), D("train_pool"), D("test")
    man = check_files(a.root)
    rr = check_requests(a.root, man, qs)
    check_build(a.root, qs, rr, pool, test, man)
    check_data(a.root, qs, pool, test)
    streams = check_schedule(pool)
    bad = missing_runs(raw, test, all_names())
    for n, why in bad.items():
        if why not in ("no answers yet", "answers but no settings file"):
            ok(False, f"{n}: {why}")
    check_runs(a.root, raw, test, streams, bad)
    check_models()
    if bad:
        print("8. Gates: not scored yet, runs are missing")
    else:
        check_gates(raw, test)
    if a.zoekt:
        check_zoekt(a.root, qs, test, a.zoekt)
    print(f"\n{len(fails)} checks failed, {len(bad)} of 30 runs and baselines missing")
    for f in fails:
        print("  FAILED " + f)
    return 1 if fails else 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
