"""Model steps. Always start through ../_env/gpu. Safe to stop and start again at any point.

  run.py gates                    pipeline checks on the first report's 500 test articles
  run.py judge  [--blocks 0-14]   judge answers for every training article
  run.py judge-test               judge answers for the 1,000 test articles
  run.py train  [--blocks 0-14]   train and test the students of each block, whole blocks in order
  run.py smoke                    short test of the whole path on spare block 90, never analysed
"""
import argparse, functools, gc, os, platform, random, sys, time, types

os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TOKENIZERS_PARALLELISM", "true")
import mlx.core as mx
import numpy as np
from huggingface_hub import snapshot_download
from mlx_lm import batch_generate, generate, load
from mlx_lm.sample_utils import make_sampler
from mlx_lm.tuner.callbacks import TrainingCallback
from mlx_lm.tuner.datasets import load_dataset
from mlx_lm import lora

from common import *
import build_sets, failures

GATE = 0.98          # share of articles whose parsed label must equal the saved one
PART = 500


def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def path_of(repo, rev):
    return snapshot_download(repo, revision=rev, local_files_only=True, allow_patterns=["*.json", "*.txt", "*.safetensors"])


def answers(model, tok, texts, batched=True):
    """Greedy answers, raw. Sorted by length inside the call only to save padding."""
    ids = [tok.apply_chat_template([{"role": "user", "content": PROMPT.format(text=t)}],
                                   add_generation_prompt=True, return_dict=False) for t in texts]
    if not batched:
        s = make_sampler(temp=0.0)
        return [generate(model, tok, prompt=p, max_tokens=MAX_NEW_TOKENS, sampler=s) for p in ids]
    order = sorted(range(len(ids)), key=lambda i: len(ids[i])); out = [None] * len(ids)
    r = batch_generate(model, tok, [ids[i] for i in order], max_tokens=MAX_NEW_TOKENS,
                       prefill_batch_size=16, completion_batch_size=32)
    for i, t in zip(order, r.texts): out[i] = t
    return out


@functools.cache                                       # the state when this process started
def env():
    import mlx_lm
    from importlib.metadata import version
    return {"mlx": version("mlx"), "mlx_lm": version("mlx-lm"), "transformers": version("transformers"),
            "python": platform.python_version(), "os": platform.platform(), "chip": mx.device_info().get("device_name"),
            "code_sha": {f: sha_file(ROOT / f) for f in ("common.py", "build_blocks.py", "build_sets.py", "run.py")},
            "protocol_sha": sha_file(ROOT / "PROTOCOL.md")}


def gates():
    old = read_jsonl(ROOT / "old/old_test.jsonl"); texts = [r["text"] for r in old]; res = {"time": now(), "env": env()}
    for name, repo, rev, adapter, saved in (
            ("judge", JUDGE, JUDGE_REV, None, "judge-3b-zero-shot.jsonl"),
            ("student", STUDENT, STUDENT_REV, str(ROOT / "old/adapter-clean-s0"), "clean-s0.jsonl")):
        want = [r["pred"] for r in read_jsonl(ROOT / "old" / saved)]
        assert [r["gold"] for r in read_jsonl(ROOT / "old" / saved)] == [r["label"] for r in old]
        model, tok = load(path_of(repo, rev), adapter_path=adapter); g = {}
        for mode in (True, False):
            t = time.time(); raw = answers(model, tok, texts, batched=mode); got = [parse(x)[0] for x in raw]
            agree = sum(a == b for a, b in zip(got, want)) / len(want); key = "batched" if mode else "one_by_one"
            write_jsonl(ROOT / f"gates/{name}_{key}.jsonl", [{"i": i, "gold": o["label"], "saved": w, "raw": x}
                                                             for i, (o, w, x) in enumerate(zip(old, want, raw))])
            g[key] = {"agree": agree, "seconds": round(time.time() - t, 1)}; g["mode"] = key if agree >= GATE else None
            say(f"gate {name} {key}: {agree:.1%} equal to the saved labels, {g[key]['seconds']} s")
            if agree >= GATE: break
        g["pass"] = g["mode"] is not None; res[name] = g
        del model, tok; gc.collect(); mx.clear_cache()
    res["pass"] = res["judge"]["pass"] and res["student"]["pass"]
    write_json(ROOT / "gates/gates.json", res); say("GATES", "PASS" if res["pass"] else "FAIL")
    return res["pass"]


def mode_of(name):
    g = read_json(ROOT / "gates/gates.json"); assert g["pass"], "gates did not pass"
    return g[name]["mode"] == "batched"


def check_frozen():
    """Before any judge answer or run: same code, plan and packages as at the gates."""
    g = read_json(ROOT / "gates/gates.json"); e = env(); changed = [k for k in ("code_sha", "protocol_sha", "mlx", "mlx_lm", "transformers") if e[k] != g["env"][k]]
    assert not changed, f"changed since the gates: {changed}. Put the old files back, or start the study again."


def judge(names):
    """names: block_00 and so on, or test. Each has a list of article rows in design/."""
    check_frozen(); batched = mode_of("judge"); model = None; t0 = time.time(); done = 0
    for name in names:
        texts, _ = load_ag_news("test" if name == "test" else "train")
        rows = read_json(ROOT / f"design/{name}.json")["rows"]
        for k in range(0, len(rows), PART):
            p = ROOT / f"judge/{name}/part_{k // PART}.jsonl"
            if p.exists(): continue
            if model is None: model, tok = load(path_of(JUDGE, JUDGE_REV))
            t = time.time(); part = rows[k:k + PART]
            raw = answers(model, tok, [texts[i] for i in part], batched)
            write_json(p.with_suffix(".meta.json"), {"end": now(), "seconds": round(time.time() - t, 1), "n": len(part),
                                                     "batched": batched, "sampling": "greedy, no seed", "env": env()})
            write_jsonl(p, [{"row": i, "raw": r} for i, r in zip(part, raw)])
            done += len(part); say(f"judge {name} part {k // PART}: {time.time() - t:.0f} s, "
                                   f"{1000 * (time.time() - t0) / done:.0f} ms per article")


class Losses(TrainingCallback):
    def __init__(self): self.log = []
    def on_train_loss_report(self, info): self.log.append({k: info[k] for k in ("iteration", "train_loss", "tokens_per_second", "peak_memory")})
    def on_val_loss_report(self, info): pass


def train_one(name, pairs, seed, texts, test, out, iters=None, set_sha=None):
    """Train on (row, label) pairs, then answer the test articles from the saved adapter."""
    meta = out / f"runs/{name}.json"
    if meta.exists(): return False
    d = out / f"text/{name}"; t0 = time.time(); start = now()
    write_jsonl(d / "train.jsonl", [{"messages": [{"role": "user", "content": PROMPT.format(text=texts[i])},
                                                  {"role": "assistant", "content": l}]} for i, l in pairs])
    a = dict(lora.CONFIG_DEFAULTS); a.update(TRAIN)
    a.update(model=path_of(STUDENT, STUDENT_REV), train=True, data=str(d), seed=seed, val_batches=0,
             steps_per_report=50, save_every=10 ** 6, adapter_path=str(out / f"adapters/{name}"))
    if iters: a["iters"] = iters
    a = types.SimpleNamespace(**a)
    np.random.seed(seed)                                  # same order of calls as mlx_lm.lora.run
    model, tok = load(a.model); tr, va, _ = load_dataset(a, tok)
    assert len(tr) == len(pairs) and len(va) == 0
    cb = Losses(); lora.train_model(a, model, tr, va, cb); t1 = time.time()
    assert np.isfinite(cb.log[-1]["train_loss"]), "training loss is not finite"
    del model, tr; gc.collect(); mx.clear_cache()
    model, tok = load(a.model, adapter_path=a.adapter_path)
    raw = answers(model, tok, test["texts"], mode_of("student")); t2 = time.time()
    write_jsonl(out / f"preds/{name}.jsonl", [{"row": i, "raw": r} for i, r in zip(test["rows"], raw)])
    write_json(meta, {"name": name, "seed": seed, "n_train": len(pairs), "set_sha": set_sha, "start": start, "end": now(),
                      "train_s": round(t1 - t0, 1), "test_s": round(t2 - t1, 1), "loss": cb.log,
                      "adapter_sha": sha_file(out / f"adapters/{name}/adapters.safetensors"), "env": env()})
    del model; gc.collect(); mx.clear_cache()
    say(f"{name}: train {t1 - t0:.0f} s, test {t2 - t1:.0f} s")
    return True


def load_test():
    t = read_json(ROOT / "design/test.json"); tx, lab = load_ag_news("test")
    assert [lab[i] for i in t["rows"]] == t["labels"]
    return {"rows": t["rows"], "texts": [tx[i] for i in t["rows"]]}


def train(blocks):
    check_frozen(); assert read_json(ROOT / "gates/g4.json")["pass"], "gate G4 did not pass"
    texts, _ = load_ag_news("train"); test = load_test(); t0 = time.time(); n = 0
    names = [(b, c) for b in blocks for c in conds_of(b)]
    left = [x for x in names if not (ROOT / f"runs/b{x[0]:02d}_{x[1]}.json").exists()]
    say(f"{len(names) - len(left)} runs already done, {len(left)} to do")
    for b in blocks:
        p = ROOT / f"sets/block_{b:02d}.json"; s = read_json(p); sha = sha_file(p)
        order = conds_of(b)[:]; random.Random(3000 + b).shuffle(order)      # so that heat or load cannot line up with a condition
        for c in order:
            if failures.gave_up(b): say(f"block {b} is given up, runs {failures.gave_up(b)} crashed {MAX_FAILS} times"); break
            name = f"b{b:02d}_{c}"
            if (ROOT / f"runs/{name}.json").exists(): continue
            failures.start(name)
            n += train_one(name, [tuple(x) for x in s[c]], TRAIN_SEED + b, texts, test, ROOT, set_sha=sha)
            failures.finish()
            if n: say(f"  {n}/{len(left)} runs, about {(time.time() - t0) / n * (len(left) - n) / 60:.0f} min left")


def smoke():
    """Whole path on the spare block: judge, sets, a short training of B and C, answers on the OLD test articles.
    Run "run.py gates" first. No accuracy is computed. Training output goes to smoke/, which is deleted afterwards."""
    b = SMOKE_BLOCK; judge([f"block_{b}"]); build_sets.build(b); out = ROOT / "smoke"
    p = ROOT / f"sets/block_{b}.json"; s = read_json(p); texts, _ = load_ag_news("train")
    old = read_jsonl(ROOT / "old/old_test.jsonl")[:100]; test = {"rows": list(range(100)), "texts": [r["text"] for r in old]}
    for c in PRIMARY: train_one(f"smoke_{c}", [tuple(x) for x in s[c]], TRAIN_SEED + b, texts, test, out, iters=50, set_sha=sha_file(p))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("step", choices=["gates", "judge", "judge-test", "train", "smoke"])
    ap.add_argument("--blocks", default=f"0-{N_BLOCKS - 1}"); a = ap.parse_args()
    lo, _, hi = a.blocks.partition("-"); bl = list(range(int(lo), int(hi or lo) + 1))
    assert set(bl) <= set(range(N_BLOCKS)), "no such block"
    if a.step == "gates": sys.exit(0 if gates() else 1)
    {"judge": lambda: judge([f"block_{b:02d}" for b in bl]), "judge-test": lambda: judge(["test"]),
     "train": lambda: train(bl), "smoke": smoke}[a.step]()
    say("done")


if __name__ == "__main__":
    main()
