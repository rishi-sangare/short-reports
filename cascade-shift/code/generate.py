"""Greedy answers with the log probability of every token. Loads a model, so run it through the gpu lock."""
import json
import os
import time

import mlx.core as mx
from mlx_lm import load
from mlx_lm.models.cache import BatchKVCache, KVCache

from common import SYSTEM

MAX_TOKENS = 96


def messages(nl, shots=()):
    m = [{"role": "system", "content": SYSTEM}]
    for s in shots:
        m += [{"role": "user", "content": s["nl"]}, {"role": "assistant", "content": s["query"]}]
    return m + [{"role": "user", "content": nl}]


class Generator:
    def __init__(self, model_id, adapter=None, float32=True):
        self.model, self.tok = load(model_id, adapter_path=adapter)
        # The weights are stored in 16-bit bfloat. Near zero its log probabilities come in steps of
        # about 0.1, which would make many confidence scores tie. All arithmetic is done in 32-bit.
        if float32:
            self.model.set_dtype(mx.float32)
        self.model.eval()
        mx.eval(self.model.parameters())
        self.eos = set(self.tok.eos_token_ids)
        self.pieces, self.prefix = {}, (None, None)

    def piece(self, t):
        if t not in self.pieces:
            self.pieces[t] = self.tok.decode([t])
        return self.pieces[t]

    def prefill(self, prompts):
        """Reads the part all prompts share once, then the rest right-padded. Returns the first logits and a cache."""
        k = 0
        while len({p[k] if k < len(p) - 1 else None for p in prompts}) == 1 and k < len(prompts[0]) - 1:
            k += 1
        n, rest = len(prompts), [p[k:] for p in prompts]
        width = max(map(len, rest))
        rpad = [width - len(r) for r in rest]
        cache = [BatchKVCache([0] * n) for _ in self.model.layers]
        if k:
            key = tuple(prompts[0][:k])
            if self.prefix[0] != key:
                one = [KVCache() for _ in self.model.layers]
                self.model(mx.array([key]), cache=one)
                mx.eval([c.state[:2] for c in one])
                self.prefix = (key, [c.keys_and_values() for c in one])
            for c, (ks, vs) in zip(cache, self.prefix[1]):
                c.update_and_fetch(mx.repeat(ks, n, axis=0), mx.repeat(vs, n, axis=0))
        for c in cache:
            c.prepare(right_padding=rpad)
        logits = self.model(mx.array([r + [0] * q for r, q in zip(rest, rpad)]), cache=cache)
        last = mx.array([len(r) - 1 for r in rest])[:, None, None]
        logits = mx.take_along_axis(logits, last, axis=1)[:, 0]
        for c in cache:
            c.finalize()
        return logits, cache

    def batch(self, prompts, share=True):
        """Greedy decoding of one batch. Stops a row at end-of-turn or at a newline.
        Returns per row: answer tokens, their logprobs, the stop token's logprob (None if cut off)."""
        n = len(prompts)
        prompts = [list(p) for p in prompts]
        logits, cache = self.prefill(prompts) if share else self.plain(prompts)
        out = [{"tokens": [], "logprobs": [], "stop": None, "stop_logprob": None} for _ in range(n)]
        live = set(range(n))
        for _ in range(MAX_TOKENS):
            logits = logits.astype(mx.float32)
            y = mx.argmax(logits, axis=-1)
            lp = mx.take_along_axis(logits, y[:, None], axis=-1)[:, 0] - mx.logsumexp(logits, axis=-1)
            mx.eval(y, lp)
            ys, lps = y.tolist(), lp.tolist()
            for i in list(live):
                if ys[i] in self.eos or "\n" in self.piece(ys[i]):
                    out[i]["stop"], out[i]["stop_logprob"] = ("eos" if ys[i] in self.eos else "newline"), lps[i]
                    live.discard(i)
                else:
                    out[i]["tokens"].append(ys[i])
                    out[i]["logprobs"].append(lps[i])
            if not live:
                break
            logits = self.model(y[:, None], cache=cache)[:, -1, :]
        return out

    def plain(self, prompts):
        """The simple way, with whole left-padded prompts. Used only by the smoke test, to check prefill()."""
        width = max(map(len, prompts))
        cache = [BatchKVCache([width - len(p) for p in prompts]) for _ in self.model.layers]
        return self.model(mx.array([[0] * (width - len(p)) + p for p in prompts]), cache=cache)[:, -1, :], cache


def predict(gen, rows, out_path, shots=(), batch=32, label="", max_batches=None):
    """Answers `rows` in fixed batches and appends each batch to out_path. A rerun skips finished batches,
    so a batch always holds the same requests and padding never changes between runs."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    part = out_path + ".part"
    done = []
    if os.path.exists(out_path):
        return
    if os.path.exists(part):
        for line in open(part):
            try:
                done.append(json.loads(line))
            except json.JSONDecodeError:
                break
        done = done[: len(done) // batch * batch]
    with open(part, "w") as f:
        for r in done:
            f.write(json.dumps(r) + "\n")
        f.flush()
        batches = [rows[i:i + batch] for i in range(0, len(rows), batch)][:max_batches]
        t_all = time.time()
        for b, chunk in enumerate(batches):
            if (b + 1) * batch <= len(done):
                assert [r["rid"] for r in chunk] == [r["rid"] for r in done[b * batch:(b + 1) * batch]]
                continue
            prompts = [gen.tok.apply_chat_template(messages(r["nl"], shots), add_generation_prompt=True) for r in chunk]
            t = time.time()
            res = gen.batch(prompts)
            sec = time.time() - t
            for r, o in zip(chunk, res):
                f.write(json.dumps({"rid": r["rid"], "id": r["id"], "kind": r["kind"], "gold": r["gold"],
                                    "pred": gen.tok.decode(o["tokens"]).strip().strip("`"), "tokens": o["tokens"],
                                    "logprobs": o["logprobs"], "stop": o["stop"], "stop_logprob": o["stop_logprob"],
                                    "batch": b, "batch_sec": round(sec, 3)}, ensure_ascii=False) + "\n")
            f.flush()
            if b % 5 == 0 or b == len(batches) - 1:
                print(f"  {label} batch {b+1}/{len(batches)}  {time.time()-t_all:.0f}s", flush=True)
    os.replace(part, out_path)
