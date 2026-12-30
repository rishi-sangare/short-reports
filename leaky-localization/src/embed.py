"""Embed chunks and issue texts with Qwen3-Embedding-0.6B in MLX. Needs the GPU, so run it through _env/gpu. Resumable by shard.

  _env/gpu .venv/bin/python src/embed.py gots|verified|selftest [--kind query|chunk] [--max-seconds N] [--is-done]
Output: index/<set>/vec/*.npy (float16, unit length) and raw/<set>/embed_log.jsonl (time per shard).
"""
import argparse, json, os, sys, time
import numpy as np
from common import *

MODEL = p("models", "qwen3-embedding-0.6b")
QPROMPT = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"   # the model's own default query prompt
DOC_TOKENS, QUERY_TOKENS, SHARD, BATCH_TOKENS = 512, 8192, 1024, 16384

class Embedder:
    def __init__(self):
        import mlx.core as mx, mlx.nn as nn
        from mlx_lm.models import qwen3
        from tokenizers import Tokenizer
        self.mx = mx; self.tok = Tokenizer.from_file(f"{MODEL}/tokenizer.json"); self.tok.no_padding(); self.tok.no_truncation()
        self.m = qwen3.Model(qwen3.ModelArgs.from_dict(json.load(open(f"{MODEL}/config.json")))).model
        w = {k: v.astype(mx.float16) for k, v in mx.load(f"{MODEL}/model.safetensors").items()}
        self.m.load_weights(list(w.items()), strict=True); mx.eval(self.m.parameters())
        self.end = self.tok.encode("x").ids[-1]; assert self.end == 151643, "the tokenizer must add the end mark whose state is the embedding"
    def ids(self, texts, limit):
        """Token ids, cut to the limit with the end mark kept. Also the full length before cutting."""
        enc = [e.ids for e in self.tok.encode_batch(texts)]
        return [x if len(x) <= limit else x[:limit - 1] + [self.end] for x in enc], [len(x) for x in enc]
    def run(self, ids):
        """ids sorted by length. Right padding is safe: attention looks back only, and the last real token is read out."""
        mx, out, i = self.mx, [], 0
        while i < len(ids):
            j, w = i, 0
            while j < len(ids) and max(w, len(ids[j])) * (j - i + 1) <= BATCH_TOKENS and j - i < 128: w = max(w, len(ids[j])); j += 1
            j = max(j, i + 1); part = ids[i:j]; w = max(map(len, part))
            h = self.m(mx.array([x + [self.end] * (w - len(x)) for x in part]))
            v = h[mx.arange(len(part)), mx.array([len(x) - 1 for x in part])].astype(mx.float32)
            v = v / mx.linalg.norm(v, axis=1, keepdims=True); mx.eval(v); out.append(np.array(v)); i = j
        v = np.concatenate(out); assert np.isfinite(v).all(); return v

def job(em, ds, kind, keys, texts, limit, stop):
    """Embed texts in shards ordered by length."""
    d = p("index", ds, "vec"); os.makedirs(d, exist_ok=True); os.makedirs(p("raw", ds), exist_ok=True); t0 = time.time()
    ids, full = em.ids(texts, limit); order = sorted(range(len(ids)), key=lambda i: (len(ids[i]), keys[i]))
    names = [keys[i] for i in order]; meta = f"{d}/{kind}_order.json"
    if os.path.exists(meta): assert json.load(open(meta)) == names, "texts changed since the last run: remove " + d
    else: json.dump(names, open(meta, "w"))
    if kind == "query": write_jsonl(p("raw", ds, "query_lengths.jsonl"), [{"h": keys[i], "tokens": full[i], "cut": full[i] > limit} for i in order])
    print(f"{ds} {kind}: {len(ids)} texts, {sum(map(len, ids))/1e6:.1f}M tokens, {sum(x > limit for x in full)} cut, tokenised in {time.time()-t0:.0f}s", flush=True)
    n_sh = -(-len(ids) // SHARD); did = tk = 0; t0 = time.time(); left = [k for k in range(n_sh) if not os.path.exists(f"{d}/{kind}_{k:04d}.npy")]
    todo = sum(len(ids[i]) for k in left for i in order[k * SHARD:(k + 1) * SHARD])
    for k in reversed(left):                    # longest first, so the time estimate errs on the safe side
        if stop and time.time() > stop: print("time limit reached, run again to go on"); return False
        t = time.time(); part = [ids[i] for i in order[k * SHARD:(k + 1) * SHARD]]; v = em.run(part).astype(np.float16)
        np.save(f"{d}/tmp.npy", v); os.replace(f"{d}/tmp.npy", f"{d}/{kind}_{k:04d}.npy")
        did += 1; tk += sum(map(len, part)); el = time.time() - t0
        with open(p("raw", ds, "embed_log.jsonl"), "a") as h: h.write(json.dumps({"kind": kind, "shard": k, "n": len(part), "tokens": sum(map(len, part)), "sec": round(time.time() - t, 2), "at": time.strftime("%F %T")}) + "\n")
        print(f"{kind} {did}/{len(left)} shards, {tk/el:.0f} tokens/s, {el/60:.1f} min done, {(todo-tk)/(tk/el)/60:.1f} min left", flush=True)
    return True

def queries(ds):
    q = {}
    for it in read_jsonl(p("data", ds, "items.jsonl")):
        for t in it["cond"].values(): q[sha(t)] = QPROMPT + t
    return q

def is_done(ds):
    """Are all vectors of this set there? Looks at file names only, loads no model."""
    d = p("index", ds, "vec"); n = {"query": len(queries(ds)), "chunk": sum(1 for _ in open(p("index", ds, "chunks.jsonl"), encoding="utf-8"))}
    return all(os.path.exists(f"{d}/{k}_order.json") and all(os.path.exists(f"{d}/{k}_{i:04d}.npy") for i in range(-(-m // SHARD))) for k, m in n.items())

def selftest(em):
    """The model card prints these four similarities. Batching and padding must not change a vector."""
    qs = [QPROMPT + "What is the capital of China?", QPROMPT + "Explain gravity"]
    ds = ["The capital of China is Beijing.", "Gravity is a force that attracts two bodies towards each other. It gives weight to physical objects and is responsible for the movement of planets around the sun."]
    v = [em.run(em.ids([t], 8192)[0])[0] for t in qs + ds]; s = np.array(v[:2]) @ np.array(v[2:]).T
    print("got", s.round(4).tolist(), "model card [[0.7646, 0.1414], [0.1355, 0.6000]]")
    assert np.abs(s - [[0.7646, 0.1414], [0.1355, 0.6]]).max() < 0.02
    ids = sorted(em.ids(qs + ds, 8192)[0], key=len); one = np.concatenate([em.run([x]) for x in ids]); c = (one * em.run(ids)).sum(1).min()
    print("smallest cosine, one at a time against batched:", c); assert c > 0.995

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("set", choices=["gots", "verified", "selftest"]); ap.add_argument("--max-seconds", type=float); ap.add_argument("--kind", choices=["query", "chunk"]); ap.add_argument("--is-done", action="store_true"); a = ap.parse_args()
    if a.is_done: ok = is_done(a.set); print(a.set, "vectors", "complete" if ok else "not complete"); sys.exit(0 if ok else 3)
    if a.set == "verified":
        from freeze import check; check()
    stop = time.time() + a.max_seconds if a.max_seconds else None; em = Embedder(); selftest(em)
    if a.set != "selftest":
        ok = True
        if a.kind != "chunk": q = queries(a.set); ok = job(em, a.set, "query", list(q), list(q.values()), QUERY_TOKENS, stop)
        if ok and a.kind != "query": c = read_jsonl(p("index", a.set, "chunks.jsonl")); ok = job(em, a.set, "chunk", [x["h"] for x in c], [x["text"] for x in c], DOC_TOKENS, stop)
        print("ALL DONE" if ok else "NOT FINISHED"); sys.exit(0 if ok else 3)
