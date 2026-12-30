"""Exact cosine search over chunk vectors. A file scores as its best chunk. CPU only, fast, rewrites its output each time.

  python src/rank_dense.py gots|verified      # needs embed.py to have finished for that set
Output: raw/<set>/dense.jsonl, same shape as bm25.jsonl. Prints progress only, never accuracy.
"""
import collections, glob, json, os, pickle, sys, time
import numpy as np
from common import *
from rank_bm25 import LONG, record

def load(ds, kind):
    names = json.load(open(p("index", ds, "vec", f"{kind}_order.json"))); fs = sorted(glob.glob(p("index", ds, "vec", f"{kind}_[0-9]*.npy")))
    v = np.concatenate([np.load(f) for f in fs]); assert len(v) == len(names), f"{kind}: {len(v)} of {len(names)} vectors, run embed.py again"
    return v, {h: i for i, h in enumerate(names)}

def main():
    ds = sys.argv[1]
    if ds == "verified":
        from freeze import check; check()
    C, ci = load(ds, "chunk"); Q, qi = load(ds, "query"); corpora = pickle.load(open(p("index", ds, "corpora.pkl"), "rb")); fc = pickle.load(open(p("index", ds, "filechunks.pkl"), "rb"))
    qi = {k: i for k, i in qi.items()}; os.makedirs(p("raw", ds), exist_ok=True); rows = []; t0 = time.time(); cache = (None,)
    items = read_jsonl(p("data", ds, "items.jsonl"))
    for n, it in enumerate(items):
        t = time.time(); corpus = corpora[it["id"]]; paths = [a for a, _ in corpus]; key = (it["repo"], it["commit"])
        if cache[0] != key:
            lists = [[ci[h] for h in fc[it["repo"], a, b]] for a, b in corpus]; assert all(lists)
            V = C[np.concatenate(lists).astype(int)].astype(np.float32); V /= np.linalg.norm(V, axis=1, keepdims=True)
            cache = (key, V, np.concatenate([[0], np.cumsum([len(x) for x in lists])[:-1]]).astype(int))
        _, V, cutp = cache; cs = list(it["cond"]); q = Q[[qi[sha(it["cond"][c])] for c in cs]].astype(np.float32); q /= np.linalg.norm(q, axis=1, keepdims=True)
        S = np.maximum.reduceat(V @ q.T, cutp, axis=0) + 2.0          # +2 keeps every file above 0; order is unchanged
        rows.append({"id": it["id"], "repo": it["repo"], "commit": it["commit"], "sec": round(time.time() - t, 3), "n_chunks": len(V),
                     "res": {f"dense|{c}": record(paths, S[:, j], it["gold"], TOPK if c in LONG else 10) for j, c in enumerate(cs)}})
        if n % 25 == 0: print(f"{n+1}/{len(items)} {time.time()-t0:.0f}s", flush=True)
    write_jsonl(p("raw", ds, "dense.jsonl"), rows); print("finished", p("raw", ds, "dense.jsonl"))
if __name__ == "__main__": main()
