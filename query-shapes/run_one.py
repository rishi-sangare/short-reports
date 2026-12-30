"""One model job. Always start it through ../_env/gpu (run.py does this).

  run_one.py train NAME --steps 250        train one adapter, then answer all test items
  run_one.py base 1.5b|7b                  untuned model with 8 examples in the prompt

Raw outputs go to raw/preds/<name>.jsonl, settings and timings to raw/meta/<name>.json.
"""
import argparse, hashlib, json, os, random, time
import mlx.core as mx
import mlx.optimizers as optim
import numpy as np
from mlx_lm import batch_generate, load as load_model
from mlx_lm.sample_utils import make_sampler
from mlx_lm.tuner.callbacks import TrainingCallback
from mlx_lm.tuner.trainer import TrainingArgs, train
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx.utils import tree_flatten
from build import HERE, OPS, OLD, REPAIR, load
from frames import SYSTEM
from schedule import BATCH, pools, runs, stream

MODELS = {"1.5b": "mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16", "7b": "mlx-community/Qwen2.5-7B-Instruct-4bit"}
LORA = {"rank": 16, "scale": 20.0, "dropout": 0.05}
LAYERS, LR, MAX_LEN, MAX_NEW, PRED_BATCH = 16, 1e-4, 768, 128, 32


def msgs(request, query=None, shots=()):
    m = [{"role": "system", "content": SYSTEM}]
    for s in shots:
        m += [{"role": "user", "content": s["request"]}, {"role": "assistant", "content": s["query"]}]
    m.append({"role": "user", "content": request})
    return m + ([{"role": "assistant", "content": query}] if query else [])


def encode(tok, row):
    full = tok.apply_chat_template(msgs(row["request"], row["query"]), return_dict=False)
    off = len(tok.apply_chat_template(msgs(row["request"]), add_generation_prompt=True, return_dict=False))
    assert len(full) <= MAX_LEN and tok.decode(full[off:]).startswith(row["query"])
    return full, off


def fixed_batches(dataset, batch_size, max_seq_length, loop=False, **_):
    """Rows in the frozen order, 8 at a time (mlx-lm would sort by length and shuffle)."""
    for i in range(0, len(dataset) - batch_size + 1, batch_size):
        part = dataset[i: i + batch_size]
        width = 1 + 32 * ((max(len(t) for t, _ in part) + 31) // 32)
        arr = np.zeros((batch_size, width), np.int32)
        for j, (t, _) in enumerate(part):
            arr[j, : len(t)] = t
        yield mx.array(arr), mx.array([(o, len(t)) for t, o in part])


def answer(model, tok, rows, name, shots=()):
    """Greedy answers to every test item, in file order."""
    os.makedirs(HERE + "/raw/preds", exist_ok=True)
    sampler, out, t0 = make_sampler(temp=0.0), [], time.time()
    for i in range(0, len(rows), PRED_BATCH):
        part = rows[i: i + PRED_BATCH]
        prompts = [tok.apply_chat_template(msgs(r["request"], shots=shots), add_generation_prompt=True) for r in part]
        t = time.time()
        res = batch_generate(model, tok, prompts, max_tokens=MAX_NEW, sampler=sampler)
        ms = (time.time() - t) * 1000 / len(part)
        for r, x in zip(part, res.texts):
            out.append({"rid": r["rid"], "raw": x, "ms": round(ms, 1)})
    path = f"{HERE}/raw/preds/{name}.jsonl"
    with open(path + ".tmp", "w") as fh:
        for o in out:
            fh.write(json.dumps(o) + "\n")
    os.replace(path + ".tmp", path)
    return time.time() - t0


class Log(TrainingCallback):
    def __init__(self):
        self.rows = []

    def on_train_loss_report(self, info):
        self.rows.append({k: round(float(v), 5) for k, v in info.items()})
        print(f"  step {info['iteration']:.0f}  loss {info['train_loss']:.4f}  {info['iterations_per_second']:.2f} it/s  peak {info['peak_memory']:.1f} GB", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["train", "base"])
    ap.add_argument("name")
    ap.add_argument("--steps", type=int, default=250)
    ap.add_argument("--data", default="", help="_partial for smoke tests")
    ap.add_argument("--smoke", action="store_true", help="made-up schedule on partial data; results are thrown away")
    a = ap.parse_args()
    t0 = time.time()
    test = load(f"{HERE}/data/test{a.data}.jsonl")
    meta = {"kind": a.kind, "name": a.name, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "mlx": mx.__version__,
            "test_sha": hashlib.sha256(open(f"{HERE}/data/test{a.data}.jsonl", "rb").read()).hexdigest()}
    if a.kind == "base":
        # 8 examples: 2 per operator from two repair frames, 2 old shapes. Fixed, the same for both models.
        p, shots = pools(a.data), []
        for op in OPS:
            fr = list(REPAIR[op])
            shots += [p[fr[0]][0], p[fr[1]][0]]
        shots += [p["old_sym_repo"][0], p["old_term_dir"][0]]
        random.Random(0).shuffle(shots)
        model, tok = load_model(MODELS[a.name])
        meta.update(model=MODELS[a.name], shots=[s["rid"] for s in shots], load_s=time.time() - t0)
        name = ("smoke-" if a.data else "") + f"base-{a.name}-8shot"
        meta["predict_s"] = answer(model, tok, test, name, shots)
    else:
        if a.smoke:
            pool = load(f"{HERE}/data/train_pool{a.data}.jsonl")
            run, rows, name = {"seed": 0}, (pool * 50)[: a.steps * BATCH], "smoke-" + a.name
        else:
            run = next(r for r in runs() if r["name"] == a.name)
            rows, name = stream(pools(), run, a.steps), a.name
        mx.random.seed(run["seed"])
        model, tok = load_model(MODELS["1.5b"])
        meta.update(run=run, model=MODELS["1.5b"], load_s=time.time() - t0, steps=a.steps, batch=BATCH, lr=LR, layers=LAYERS, lora=LORA,
                    stream_sha=hashlib.sha256("\n".join(r["rid"] for r in rows).encode()).hexdigest(),
                    repair_slots={op: sum(r["op"] == op for r in rows) for op in OPS},
                    repair_examples_seen={op: len({r["rid"] for r in rows if r["op"] == op}) for op in OPS},
                    repair_rids=sorted({r["rid"] for r in rows if r["op"]}))
        model.freeze()
        mx.random.seed(run["seed"])
        linear_to_lora_layers(model, LAYERS, LORA)
        data = [encode(tok, r) for r in rows]
        adir = f"{HERE}/adapters/{name}"
        os.makedirs(adir, exist_ok=True)
        json.dump({"fine_tune_type": "lora", "num_layers": LAYERS, "lora_parameters": LORA, "model": MODELS["1.5b"]}, open(adir + "/adapter_config.json", "w"))
        log, t = Log(), time.time()
        train(model, optim.AdamW(learning_rate=LR), data, None,
              TrainingArgs(batch_size=BATCH, iters=a.steps, steps_per_report=25, steps_per_save=10**9, max_seq_length=MAX_LEN,
                           adapter_file=adir + "/adapters.safetensors"), iterate_batches=fixed_batches, training_callback=log)
        meta.update(train_s=time.time() - t, loss=log.rows, trainable=int(sum(v.size for _, v in tree_flatten(model.trainable_parameters()))),
                    adapter_sha=hashlib.sha256(open(adir + "/adapters.safetensors", "rb").read()).hexdigest())
        model.eval()
        mx.clear_cache()
        meta["predict_s"] = answer(model, tok, test, name)
    meta["total_s"], meta["peak_gb"] = time.time() - t0, mx.get_peak_memory() / 1e9
    os.makedirs(HERE + "/raw/meta", exist_ok=True)
    json.dump(meta, open(f"{HERE}/raw/meta/{name}.json", "w"), indent=1)
    print(f"{name} done in {meta['total_s']:.0f}s (train {meta.get('train_s', 0):.0f}s, predict {meta['predict_s']:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
