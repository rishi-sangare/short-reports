"""Short GPU check, at most 3 minutes. Writes only to a temporary folder. Uses validation and training
requests, never the test split. Run it through the gpu lock.

    <gpu> python tests/smoke.py train,gen,big 25

SMOKE_ADAPTER may name an existing adapter folder, so that the numbers come from a trained model."""
import os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code"))
from collections import Counter
import run
from common import DATA, SMALL, read_jsonl
what = sys.argv[1]
tmp = tempfile.mkdtemp()
if "train" in what:
    t = time.time(); run.train("all", iters=int(sys.argv[2]), out=tmp + "/ad", raw=tmp + "/raw"); print("train s", time.time() - t)
    print(open(tmp + "/raw/train.log").read()[-1500:])
if "gen" in what:
    from generate import Generator
    ad = os.environ.get("SMOKE_ADAPTER") or tmp + "/ad"
    rows = read_jsonl(os.path.join(DATA, "valid.jsonl"))[:64]
    res = {}
    for f32 in (True, False):
        t = time.time(); g = Generator(SMALL, ad, float32=f32); print("load", time.time() - t)
        P = [g.tok.apply_chat_template(__import__("generate").messages(r["nl"]), add_generation_prompt=True) for r in rows]
        t = time.time(); a = g.batch(P[:32]) + g.batch(P[32:]); dt = time.time() - t
        b = g.batch(P[:32]) + g.batch(P[32:])
        m = [min(o["logprobs"]) for o in a]
        t = time.time(); c = g.batch(P[:32], share=False) + g.batch(P[32:], share=False)
        print("whole prompts ms/req", (time.time() - t) / 64 * 1000, "same text", sum(x["tokens"] == y["tokens"] for x, y in zip(a, c)), "/64, max diff min-lp",
              max(abs(min(x["logprobs"]) - min(y["logprobs"])) for x, y in zip(a, c)))
        print("f32" if f32 else "bf16", "ms/req", dt / 64 * 1000, "repeat identical", a == b, "distinct min logprobs", len(set(m)), Counter(o["stop"] for o in a))
        res[f32] = a
        if f32:
            one = [g.batch([p])[0] for p in P[:12]]
            print("alone vs batch: same text", sum(x["tokens"] == y["tokens"] for x, y in zip(one, a)), "/12 max diff min-lp",
                  max(abs(min(x["logprobs"]) - min(y["logprobs"])) for x, y in zip(one, a)))
            for r, o in list(zip(rows, a))[:12]: print(r["gold"], "|", g.tok.decode(o["tokens"]), "|", round(min(o["logprobs"]), 4), round(o["stop_logprob"] or 0, 4))
    print("same text f32/bf16", sum(x["tokens"] == y["tokens"] for x, y in zip(res[True], res[False])), "/64")
if "big" in what:
    import json
    from generate import Generator, messages
    from common import BIG, KINDS
    t = time.time(); g = Generator(BIG, float32=False); print("load", time.time() - t)
    sh = json.load(open(os.path.join(DATA, "shots.json")))
    rows = read_jsonl(os.path.join(DATA, "valid.jsonl"))[:32]
    P = [g.tok.apply_chat_template(messages(r["nl"], [sh[k] for k in KINDS if k != "or_terms"]), add_generation_prompt=True) for r in rows]
    t = time.time(); a = g.batch(P[:16]) + g.batch(P[16:]); print("ms/req", (time.time() - t) / 32 * 1000)
    t = time.time(); c = g.batch(P[:16], share=False); print("whole prompts ms/req", (time.time() - t) / 16 * 1000, "same text", sum(x["tokens"] == y["tokens"] for x, y in zip(a, c)), "/16")
    for r, o in list(zip(rows, a))[:4]: print(r["gold"], "|", g.tok.decode(o["tokens"]))
import shutil
shutil.rmtree(tmp)
