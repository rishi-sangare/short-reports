"""Run every distinct query (gold and predicted) on a local Zoekt server and save the file set it finds.
No model. Two passes, so that an unstable search shows up.

    python code/score.py              # writes raw/search.jsonl and raw/filter_check.json
    python code/score.py --gold-only  # reference queries only, writes raw/gold_search.jsonl and raw/filter_check.json
"""
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

from common import DATA, FOLDS, KINDS, RAW, ROOT, clauses, field, read_jsonl, write_json, write_jsonl

PORT = 6171
# The pilot asked for 20 files, and with that setting Zoekt stops searching early, so its file counts and
# file sets were partial. These limits are high enough that every search runs to the end.
OPTS = {"MaxDocDisplayCount": 1_000_000, "ShardMaxMatchCount": 100_000_000, "TotalMaxMatchCount": 100_000_000,
        "MaxWallTime": 60_000_000_000}


def search(q):
    if not q.strip():
        return {"status": "invalid", "n_files": 0, "files": []}
    body = json.dumps({"Q": q, "Opts": OPTS}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/search", body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            res = json.load(r).get("Result") or {}
    except urllib.error.HTTPError as e:
        if e.code == 400:
            return {"status": "invalid", "n_files": 0, "files": [], "error": e.read().decode()[:200]}
        raise
    files = sorted(f["Repository"] + "/" + f["FileName"] for f in res.get("Files") or [])
    return {"status": "ok", "n_files": res.get("FileCount", 0), "files": files,
            "incomplete": len(files) != res.get("FileCount", 0) or bool(res.get("ShardsSkipped") or res.get("Crashes") or res.get("FilesSkipped"))}


def key(r):
    if r["status"] != "ok":
        return r["status"]
    return hashlib.sha1("\n".join(r["files"]).encode()).hexdigest()


class Server:
    tries = 120

    def __enter__(self):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                raise RuntimeError(f"port {PORT} already answers. Stop that server first, it may hold another index.")
        exe = os.path.expanduser("~/go/bin/zoekt-webserver")
        self.log = open(os.path.join(RAW, "zoekt.log"), "w")
        self.p = subprocess.Popen([exe, "-index", os.path.join(ROOT, "index"), "-rpc", "-listen", f"127.0.0.1:{PORT}"],
                                  stdout=self.log, stderr=self.log)
        try:
            for _ in range(self.tries):
                assert self.p.poll() is None, "zoekt server stopped, see raw/zoekt.log"
                try:
                    if search("repo:^cobra$ sym:ExecuteC")["n_files"]:
                        assert self.p.poll() is None, "another server answered, ours stopped"
                        return self
                except OSError:
                    pass
                time.sleep(0.5)
            raise RuntimeError("zoekt did not start, or the index is empty")
        except BaseException:           # __exit__ is not called when __enter__ fails
            self.stop()
            raise

    def stop(self):
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGTERM)
            try:
                self.p.wait(20)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait()
        self.log.close()

    def __exit__(self, *a):
        self.stop()


def variants(q):
    """The query with one filter left out, for every filter it has. A definition search (sym:) becomes a plain word.
    (a or b) keeps only a. A plain word or pattern itself is never removed."""
    cs, out = clauses(q), {}
    for i, c in enumerate(cs):
        rest = cs[:i] + cs[i + 1:]
        f = field(c)
        if f == "sym":
            out["sym: becomes a plain word"] = " ".join(rest + [c[4:]])
        elif f != "text":
            out[f + ": left out"] = " ".join(rest)
        elif re.fullmatch(r"\(\w+ or \w+\)", c):
            out["second name left out"] = " ".join(rest + [c[1:-1].split(" or ")[0]])
    return out


def filter_check(gold_key):
    """For the test split's reference queries: how often does leaving a filter out find exactly the same files?
    Where this is common, 'same files' cannot see that a model left the filter out."""
    kind = {r["gold"]: r["kind"] for r in read_jsonl(os.path.join(DATA, "test.jsonl"))}
    n = {}
    for q in sorted(kind):
        for name, v in variants(q).items():
            c = n.setdefault((KINDS.index(kind[q]), name), [0, 0])
            c[0] += key(search(v)) == gold_key[q]
            c[1] += 1
    return [{"kind": KINDS[k], "change": name, "same_files": a, "queries": b} for (k, name), (a, b) in sorted(n.items())]


def main(gold_only=False):
    os.makedirs(RAW, exist_ok=True)
    items = read_jsonl(os.path.join(DATA, "items.jsonl"))
    qs = {e["query"] for e in items}
    if not gold_only:
        for sub in ("small", "big"):
            for f in FOLDS:
                for part in ("test", "valid"):
                    p = os.path.join(RAW, sub, f, part + ".jsonl")
                    if os.path.exists(p):
                        qs |= {r["pred"] for r in read_jsonl(p)}
    qs, rows, t = sorted(qs), [], time.time()
    with Server():
        first = [search(q) for q in qs]
        second = [key(search(q)) for q in reversed(qs)][::-1]
        check = filter_check({q: key(r) for q, r in zip(qs, first)})
    for q, a, b in zip(qs, first, second):
        rows.append({"query": q, "status": a["status"], "n_files": a["n_files"], "files_key": key(a),
                     "stable": key(a) == b, "incomplete": a.get("incomplete", False)})
    write_jsonl(os.path.join(RAW, "gold_search.jsonl" if gold_only else "search.jsonl"), rows)
    write_json(os.path.join(RAW, "filter_check.json"), check)
    by = {r["query"]: r for r in rows}
    gold = [by[e["query"]] for e in items]
    print(f"{len(qs)} queries, {time.time()-t:.0f}s, unstable {sum(not r['stable'] for r in rows)}, "
          f"incomplete {sum(r['incomplete'] for r in rows)}, invalid {sum(r['status'] != 'ok' for r in rows)}, "
          f"gold finding at least one file: {sum(g['n_files'] > 0 for g in gold)}/{len(gold)}")


if __name__ == "__main__":
    main("--gold-only" in sys.argv)
