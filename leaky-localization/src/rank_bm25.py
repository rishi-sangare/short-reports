"""BM25 over whole files and the name-matching control. CPU only, resumable, one JSON line per issue and system.

  python src/rank_bm25.py gots
  python src/rank_bm25.py loc|verified  # refuses to run until freeze.py has been run and nothing has changed since
Output: raw/<set>/bm25.jsonl. This script prints progress only, never accuracy.
"""
import argparse, collections, json, math, os, pickle, time
import numpy as np
from common import *
from freeze import check

K1, B = 1.2, 0.75
# system -> (times the path is written into the document, how repeated query words count)
SYSTEMS = {"bm25": (1, "sum"), "bm25_path10": (10, "sum"), "bm25_path40": (40, "sum"), "bm25_binary": (1, "set")}
MAIN = ("orig", "name_deleted"); LONG = MAIN + ("frame_deleted",)      # LONG: conditions that keep 100 files, needed for the hybrid

class Index:
    def __init__(self, pk, corpus, boost):
        V, docs = pk["vocab"], pk["docs"]; self.V = V; self.paths = [a for a, _ in corpus]; n = self.n = len(corpus)
        ids, tf, di = [], [], []; self.len = np.zeros(n)
        for j, (a, b) in enumerate(corpus):
            for (i, c), w in ((docs[b], 1), (docs["path:" + a], boost)):
                ids.append(i); tf.append(c * w); di.append(np.full(len(i), j, np.int32)); self.len[j] += int(c.sum()) * w
        ids, tf, di = map(np.concatenate, (ids, tf, di))
        o = np.argsort(ids, kind="stable"); self.ids, self.tf, self.di = ids[o], tf[o].astype(float), di[o]
        self.start = np.searchsorted(self.ids, np.arange(len(V) + 1)); self.norm = K1 * (1 - B + B * self.len / self.len.mean())
    def score(self, text, mode):
        s = np.zeros(self.n)
        for w, q in collections.Counter(tokens(text)).items():
            i = self.V.get(w)
            if i is None: continue
            a, b = self.start[i], self.start[i + 1]
            if a == b: continue
            tf = np.bincount(self.di[a:b], weights=self.tf[a:b], minlength=self.n); df = int((tf > 0).sum())      # body and path counts are added first
            s += (q if mode == "sum" else 1) * math.log(1 + (self.n - df + .5) / (df + .5)) * tf * (K1 + 1) / (tf + self.norm)
        return s

def top(paths, s, k):
    """Highest score first, ties by path. Files with score 0 are not returned."""
    o = np.argsort(-s, kind="stable")          # paths come sorted from git, so a stable sort breaks ties by path
    return [int(j) for j in o[:k] if s[j] > 0]

def record(paths, s, gold, k):
    o = top(paths, s, len(paths)); pos = {paths[j]: r + 1 for r, j in enumerate(o)}
    return {"top": [paths[j] for j in o[:k]], "score": [round(float(s[j]), 5) for j in o[:k]], "gold_rank": {g: pos.get(g) for g in gold}}

def name_matcher(text, R, corpus_paths):
    """Control that only follows file names in the text: longest path match first, then order in the text."""
    s = np.zeros(len(corpus_paths)); at = {a: j for j, a in enumerate(corpus_paths)}; ms = mentions(text)
    for r, m in enumerate(ms):
        for f in R.resolve(m[2]):
            if f in at: s[at[f]] = max(s[at[f]], len(m[2]) * ("/" in m[2]) + 1 - r / (len(ms) + 1))
    return s

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("set", choices=["gots", "loc", "verified"])
    ds = ap.parse_args().set
    if ds != "gots": check()                   # no way round it: the locked sets cannot be ranked, or written elsewhere, before the freeze
    out = p("raw", ds, "bm25.jsonl"); os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set(); good = []
    if os.path.exists(out):                    # drop a half-written last line after an interruption
        for l in open(out):
            try: r = json.loads(l); good.append(l); done.add(r["id"])
            except json.JSONDecodeError: print("dropped a broken line")
        open(out, "w").writelines(good)
    items = read_jsonl(p("data", ds, "items.jsonl")); corpora = pickle.load(open(p("index", ds, "corpora.pkl"), "rb"))
    # facts about each issue without its text, so the analysis needs nothing outside raw/
    write_jsonl(os.path.join(os.path.dirname(out), "facts.jsonl"), [{k: v for k, v in i.items() if k not in ("cond", "line_spans")} | {"text_changed": sorted(c for c, t in i["cond"].items() if t != i["cond"]["orig"])} for i in items])
    pk, cur, cache, t0 = None, None, {}, time.time()
    with open(out, "a") as h:
        for n, it in enumerate(items):
            if it["id"] in done: continue
            t = time.time()
            if it["repo"] != cur: pk = pickle.load(open(p("index", ds, it["repo"].replace("/", "_") + ".pkl"), "rb")); cur = it["repo"]; cache = {}
            corpus = corpora[it["id"]]; paths = [x for x, _ in corpus]; assert paths == sorted(paths, key=lambda z: z.encode("utf-8", "surrogateescape"))
            key = it["commit"]
            if key not in cache:
                cache = {key: ({bo: Index(pk, corpus, bo) for bo in {b for b, _ in SYSTEMS.values()}}, Repo([x for x, _ in ls_tree(repo_dir(ds, it["repo"]), key)]))}
            ix, R = cache[key]; res = {}
            for c, text in it["cond"].items():
                for name, (bo, mode) in SYSTEMS.items():
                    if name == "bm25" or c in MAIN: res[f"{name}|{c}"] = record(paths, ix[bo].score(text, mode), it["gold"], TOPK if c in LONG else 10)
                if c in MAIN: res[f"name_matcher|{c}"] = record(paths, name_matcher(text, R, paths), it["gold"], 10)
            h.write(json.dumps({"id": it["id"], "repo": it["repo"], "commit": key, "sec": round(time.time() - t, 3), "res": res}) + "\n"); h.flush()
            if n % 25 == 0: print(f"{n+1}/{len(items)} {it['id']} {time.time()-t0:.0f}s", flush=True)
    print("finished", out)

if __name__ == "__main__": main()
