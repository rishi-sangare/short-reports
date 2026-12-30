"""Data building, CPU only.

  python build.py queries   sample gold queries from the corpus -> data/queries.jsonl
  python build.py freeze    pick checked requests, split, assert -> data/train_pool.jsonl, data/test.jsonl, data/MANIFEST.json

Between the two, describe.py (GPU) writes the requests.
"""
import collections, hashlib, json, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from canon import canon, has_op, op_right
from frames import *

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261230
MAX_FILES = 200
# rows wanted per frame
OLD_ROWS, OLD_TEST, SEEN_TEST, UNSEEN_TEST = 250, 15, 10, 30
DOSES = [12, 40, 160]
ERR_RE = re.compile(r"(?:errors\.New|fmt\.Errorf|new Error|throw new \w*Error)\(\s*([\"'`])([^\"'`%\\]{12,70})\1")
GOM_RE = re.compile(r"^func \(\w+ \*?(\w+)(?:\[[^\]]*\])?\) (\w+)\(")


def frames_for(op, seed):
    """The single frame used by the one-frame arm: rotates over seeds."""
    return list(REPAIR[op])[(seed + OPS.index(op)) % 4]


def pool_size(frame):
    """160 rows for the frames that the one-frame arm repairs at dose 160 (seeds 0 and 1), else 80."""
    return 160 if any(frame == frames_for(op, s) for op in OPS for s in (0, 1)) else 80


def zoekt(q):
    p = subprocess.run([os.path.expanduser("~/go/bin/zoekt"), "-index_dir", HERE + "/index/zoekt", "-r", "-l", "--", q],
                       capture_output=True, text=True, timeout=120)
    return p.returncode == 0, sorted(set(p.stdout.splitlines()))


def side(name):
    """Fixed split of names: 1 in 4 names can only be used in test items."""
    return "test" if int(hashlib.sha1(name.lower().encode()).hexdigest(), 16) % 4 == 0 else "train"


def no_test(s):
    return "test" not in s.lower().replace("vitest", "")


def name_ok(n):
    return bool(6 <= len(n) <= 40 and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", n)
                and (re.search(r"[a-z0-9][A-Z]", n) or "_" in n.strip("_")) and no_test(n))


def top(p, d):
    return "/".join(os.path.dirname(p).split("/")[:d])


class Corpus:
    def __init__(self):
        self.sym, self.any, self.err, self.gom = [collections.defaultdict(list) for _ in range(4)]
        self.files, self.byfile, self.bydir = collections.defaultdict(set), collections.defaultdict(list), collections.defaultdict(list)
        seen = set()
        for line in open(HERE + "/index/chunks.jsonl"):
            c = json.loads(line)
            r, p, n = c["repo"], c["path"], c["name"]
            if not no_test(p):
                continue
            if name_ok(n) and (r, p, n) not in seen:
                seen.add((r, p, n))
                self.sym[r].append((n, p))
                self.byfile[r, p].append(n)
                if top(p, 2):
                    self.bydir[r, top(p, 2)].append(n)
            for _, m in ERR_RE.findall(c["text"]):
                if len(m.split()) >= 3 and "$" not in m and no_test(m) and m == m.strip() and not re.search(r"\s\s|[\n\t]", m):
                    self.err[r].append((m, p))
            b = os.path.basename(p)
            if len(os.path.splitext(b)[0]) >= 5:
                self.files[r].add(b)
            ls = c["text"].split("\n", 3)
            m = GOM_RE.match(ls[2]) if len(ls) > 2 else None
            if m and name_ok(m.group(1)) and name_ok(m.group(2)):
                self.gom[r].append(m.groups())
        self.files = {k: sorted(v) for k, v in self.files.items()}


def sample(C, frame, want_side, rng):
    """One candidate (facts) for a frame, or None if the draw does not fit."""
    op, main, extra = FRAMES[frame]
    f = {}
    if op == "lang":
        f["lang"] = "go" if main == "gometh" else rng.choice(["go", "typescript"])
        repos = TS_REPOS if f["lang"] == "typescript" else [r for r in REPOS if r not in TS_REPOS]
    elif op == "notest" or main == "gometh":
        repos = [r for r in REPOS if r not in TS_REPOS]
    else:
        repos = REPOS
    src = {"err": C.err, "gometh": C.gom, "fname": C.files}.get(main, C.sym)
    r = rng.choices(repos, [len(src.get(x, [])) ** 0.5 for x in repos])[0]
    item = rng.choice(src[r])
    f["repo"] = r
    if main == "err":
        f["error"], path = item
        key = [f["error"]]
    elif main == "gometh":
        f["receiver"], f["method"] = item
        key = list(item)
        if any(side(k) != want_side for k in key):
            return None
    elif main == "fname":
        f["file"] = item
        key = [item]
    else:
        n, path = item
        d = top(path, 3 if main in ("sym", "orsym") else 2)
        names = [n]
        k = {"or": 2, "orsym": 2, "or3": 3}.get(main, 1)
        if "infile" in extra:
            near = C.byfile[r, path]
            f["file"] = os.path.basename(path)
            if side(f["file"]) != want_side:
                return None
        elif "dir" in extra and k > 1:
            near = [m for m, p in C.sym[r] if p.startswith(d + "/")] if d else []
        else:
            near = [m for m, _ in C.sym[r]]
        near = [m for m in near if side(m) == want_side]
        for _ in range(50):
            if len(names) == k or not near:
                break
            m = rng.choice(near)
            if m.lower() not in [x.lower() for x in names]:
                names.append(m)
        if len(names) < k:
            return None
        key, f["names"] = names, names
        if "dir" in extra:
            if not d or not re.search(r"[A-Za-z]{2}", d):
                return None
            f["dir"] = d
    if any(side(k) != want_side for k in key) and main != "gometh":
        return None
    if "repo" not in extra:
        f["src_repo"] = f.pop("repo")
    f["_key"] = [k.lower() for k in key]
    return f


def cells():
    """(cell name, frame, side, rows wanted, candidates to make)"""
    out = []
    for fr in OLD:
        out += [(fr, "train", OLD_ROWS), (fr, "test", OLD_TEST)]
    for op in OPS:
        for fr in REPAIR[op]:
            out += [(fr, "train", pool_size(fr)), (fr, "test", SEEN_TEST)]
        for fr in UNSEEN[op]:
            out.append((fr, "test", UNSEEN_TEST))
    return out


def queries():
    C = Corpus()
    rng = random.Random(SEED)
    used, seen, out, stats = set(), set(), [], {}
    ex = ThreadPoolExecutor(8)
    # frames that need scarce material (TypeScript errors) go first, test before train
    order = sorted(cells(), key=lambda c: (c[1] != "test", FRAMES[c[0]][1] != "err"))
    for frame, sd, want in order:
        # each query yields up to 2 requests; old training shapes use both, all else uses one
        need = int((want / 2 if frame in OLD and sd == "train" else want) * 1.6) + 6
        st, kept, tries = collections.Counter(), [], 0
        while len(kept) < need and tries < 400:
            tries += 1
            batch, bk = [], set()
            for _ in range(400):
                f = sample(C, frame, sd, rng)
                if not f:
                    st["no fit"] += 1
                    continue
                k = f.pop("_key")
                if any(x in used or x in bk for x in k):
                    st["name already used"] += 1
                    continue
                q = render(frame, f)
                bk.update(k)
                batch.append((f, k, q))
                if len(batch) == 24:
                    break
            for (f, k, q), (ok, files) in zip(batch, ex.map(zoekt, [b[2] for b in batch])):
                if len(kept) == need:
                    break
                if not ok or not files:
                    st["no result"] += 1
                elif len(files) > MAX_FILES:
                    st["over 200 files"] += 1
                elif repr(canon(q)) in seen:
                    st["duplicate"] += 1
                else:
                    seen.add(repr(canon(q)))
                    used.update(k)
                    kept.append({"id": f"{frame}-{sd}-{len(kept):03d}", "frame": frame, "op": FRAMES[frame][0], "side": sd,
                                 "facts": f, "query": q, "constraints": constraints(frame, f), "n_files": len(files)})
        stats[f"{frame}/{sd}"] = {"wanted_rows": want, "queries": len(kept), "needed": need, **st}
        print(f"{frame:22s} {sd:5s} want {want:3d} rows, made {len(kept)}/{need} queries  {dict(st)}", flush=True)
        out += kept
    # drop test queries whose names, error text or file names also occur inside any training query
    blob = "\n".join(e["query"].lower().replace("\\", "") for e in out if e["side"] == "train")
    bad = {e["id"] for e in out if e["side"] == "test" and leaks(e, blob)}
    out = [e for e in out if e["id"] not in bad]
    print(f"dropped {len(bad)} test queries that share a name with a training query: {sorted(bad)}")
    left = collections.Counter(e["frame"] for e in out if e["side"] == "test")
    print("test queries left, smallest cells:", left.most_common()[-6:])
    os.makedirs(HERE + "/data", exist_ok=True)
    with open(HERE + "/data/queries.jsonl", "w") as fh:
        for e in out:
            fh.write(json.dumps(e) + "\n")
    json.dump(stats, open(HERE + "/data/query_stats.json", "w"), indent=1)


LABEL_RE = re.compile(r"^(a |the )?(short|natural|longer|question)[^:\"]{0,40}:\s*", re.I)


def parse(raw):
    """The two requests in one raw model answer: [(style, text)]."""
    out = []
    for line in raw.splitlines():
        m = re.match(r"\s*([12])[.)]\s*(.+)", line)
        if m:
            t = LABEL_RE.sub("", m.group(2).strip()).strip()
            if len(t) > 1 and t[0] == t[-1] == '"' and t.count('"') == 2:
                t = t[1:-1].strip()
            out.append(({"1": "short", "2": "long"}[m.group(1)], t))
    return out


def accepted(qs, raws, reasons=None):
    """id -> {style: text}: first accepted request of each style over attempts."""
    byid, got = {e["id"]: e for e in qs}, {}
    for r in raws:
        e = byid.get(r["id"])
        if not e:
            continue
        for style, t in parse(r["raw"]):
            why = check(t, e["frame"], e["facts"])
            if reasons is not None:
                reasons[e["frame"]][why or "ok"] += 1
            if not why:
                got.setdefault(e["id"], {}).setdefault(style, t)
    return got


def cell_rows(ids, got, both):
    """Rows of a cell in candidate order. One row per query, style alternating
    where possible, or both requests when both is set."""
    rows = []
    for n, i in enumerate(ids):
        g = got.get(i, {})
        if both:
            rows += [(i, s, g[s]) for s in ("short", "long") if s in g]
        elif g:
            s = ("short", "long")[len(rows) % 2]
            s = s if s in g else next(iter(g))
            rows.append((i, s, g[s]))
    return rows


def load(p):
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def keyset(e):
    f = e["facts"]
    return f.get("names", []) + [f[k] for k in ("error", "method", "receiver", "file") if k in f]


def leaks(e, blob):
    """Names, error text or file names of a test query that occur in the training text."""
    return [k for k in keyset(e) if re.search(r"(?<![a-z0-9_])" + re.escape(k.lower()) + r"(?![a-z0-9_])", blob)]


def freeze(partial=False):
    qs, raws = load(HERE + "/data/queries.jsonl"), load(HERE + ("/raw/smoke_requests.jsonl" if partial else "/data/requests_raw.jsonl"))
    reasons = collections.defaultdict(collections.Counter)
    got = accepted(qs, raws, reasons)
    byid = {e["id"]: e for e in qs}
    train, test, short, leaked = [], [], [], []
    texts, blob = set(), ""
    for frame, sd, want in sorted(cells(), key=lambda c: c[1] == "test"):  # training rows first
        if sd == "test" and not blob:
            blob = "\n".join(r["request"].lower() + "\n" + r["query"].lower().replace("\\", "") for r in train)
        ids = [e["id"] for e in qs if e["frame"] == frame and e["side"] == sd]
        if sd == "test":
            bad = [i for i in ids if i in got and leaks(byid[i], blob)]
            leaked += bad
            ids = [i for i in ids if i not in bad]
        rows = []
        for i, style, t in cell_rows(ids, got, frame in OLD and sd == "train"):
            if t.lower() not in texts and len(rows) < want:
                texts.add(t.lower())
                rows.append({"rid": f"{i}-{style}", "id": i, "frame": frame, "op": byid[i]["op"], "style": style, "request": t,
                             "query": byid[i]["query"], "facts": byid[i]["facts"]})
        if len(rows) < want:
            short.append((frame, sd, len(rows), want))
        (test if sd == "test" else train).extend(rows)
    assert not [r["rid"] for r in test if leaks(r, blob)]
    for r in train + test:
        assert check(r["request"], r["frame"], r["facts"]) is None, r
        t = canon(r["query"])
        assert t[0] != "bad"
        for op in OPS:
            assert has_op(t, op) == (r["op"] == op), (op, r)
        if r["op"]:
            assert op_right(t, t, r["op"])
    assert len({r["rid"] for r in train + test}) == len(train) + len(test)
    assert not {r["id"] for r in train} & {r["id"] for r in test}
    assert not {repr(canon(r["query"])) for r in train} & {repr(canon(r["query"])) for r in test}
    print("rows short of target:", short or "none")
    print("test candidates dropped because a name occurs in training text:", leaked or "none")
    if not partial:
        assert not short, "some cells are short: run describe.py again or make more candidates"
    suffix = "_partial" if partial else ""
    for name, rows in (("train_pool", train), ("test", test)):
        with open(f"{HERE}/data/{name}{suffix}.jsonl", "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    man = {"rows": {f"{f}/{s}": sum(r["frame"] == f for r in (test if s == "test" else train)) for f, s, _ in cells()},
           "request_checks": {k: dict(v) for k, v in reasons.items()}, "partial": partial, "dropped_test_candidates": leaked,
           "sha256": {p: hashlib.sha256(open(f"{HERE}/{p}", "rb").read()).hexdigest() for p in
                      ("canon.py", "frames.py", "build.py", "schedule.py", "run_one.py", "stats.py", "data/queries.jsonl", f"data/train_pool{suffix}.jsonl", f"data/test{suffix}.jsonl")
                      if os.path.exists(f"{HERE}/{p}")},
           "recorded_not_enforced": {p: hashlib.sha256(open(f"{HERE}/{p}", "rb").read()).hexdigest() for p in
                                     ("analyze.py", "describe.py", "run.py", "run_main.sh", "PROTOCOL.md") if os.path.exists(f"{HERE}/{p}")}}
    json.dump(man, open(f"{HERE}/data/MANIFEST{suffix}.json", "w"), indent=1)
    print(f"train pool {len(train)} rows, test {len(test)} rows")


def show():
    """Print 4 random rows of every cell of the frozen data, for reading by eye."""
    for name in ("train_pool", "test"):
        rows = load(f"{HERE}/data/{name}.jsonl")
        for f in dict.fromkeys(r["frame"] for r in rows):
            print(f"\n## {name} {f}")
            for r in random.Random(4).sample([r for r in rows if r["frame"] == f], 4):
                print(f"  {r['request']}\n      {r['query']}")


if __name__ == "__main__":
    {"show": show, "queries": queries, "freeze": freeze, "partial": lambda: freeze(True)}[sys.argv[1]]()
