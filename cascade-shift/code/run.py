"""Main runner. Resumable: every finished step leaves a file, and a rerun skips it.

    <gpu> python code/run.py all              # everything, in order
    <gpu> python code/run.py small [--fold F] # fine-tune one or all small models, then answer test and valid
    <gpu> python code/run.py repeat           # answer 64 test requests again with the "all" model (gate G2)
    <gpu> python code/run.py big              # big model, 10 prompts
    python code/run.py score                  # Zoekt only, no model
    python code/run.py status

A training run that is cut short starts again from step 0, because the optimiser state is not saved.
"""
import argparse
import importlib.metadata as md
import json
import os
import platform
import shutil
import subprocess
import sys
import time

from common import (ADAPTERS, BIG, DATA, FOLDS, ITERS, KINDS, RAW, ROOT, SMALL, TRAIN_SEED, read_jsonl, sha256,
                    write_json)

T0 = time.time()


def say(*a):
    print(f"[{time.strftime('%H:%M:%S')} +{(time.time()-T0)/60:5.1f}m]", *a, flush=True)


def versions():
    return {"python": platform.python_version(), "macos": platform.mac_ver()[0], "mlx": md.version("mlx"),
            "mlx_lm": md.version("mlx-lm"), "transformers": md.version("transformers")}


def revision(model_id):
    d = os.path.expanduser(f"~/.cache/huggingface/hub/models--{model_id.replace('/', '--')}/refs/main")
    return open(d).read().strip() if os.path.exists(d) else None


def check_data():
    m = json.load(open(os.path.join(DATA, "manifest.json")))
    for f, s in m["sha256"].items():
        assert sha256(os.path.join(DATA, f)) == s, f"{f} changed since the split was frozen"
    say("data matches the manifest")


def lora_config(fold, iters=ITERS, out=None):
    # The pilot's recipe (data/source/old_lora.yaml) with two changes: 500 steps, and the validation loss is
    # read less often. The loss is only logged. The last step is always used.
    return {"model": SMALL, "train": True, "data": os.path.join(DATA, "train", fold),
            "adapter_path": out or os.path.join(ADAPTERS, fold), "fine_tune_type": "lora", "mask_prompt": True,
            "num_layers": 16, "lora_parameters": {"rank": 16, "scale": 20.0, "dropout": 0.05}, "batch_size": 8,
            "iters": iters, "learning_rate": 1.0e-4, "optimizer": "adamw", "steps_per_report": 25,
            "steps_per_eval": 250, "val_batches": 25, "save_every": iters, "max_seq_length": 768,
            "grad_checkpoint": True, "seed": TRAIN_SEED}


def train(fold, iters=ITERS, out=None, raw=None):
    cfg = lora_config(fold, iters, out)
    raw = raw or os.path.join(RAW, "small", fold)
    done = os.path.join(raw, "train.json")
    weights = os.path.join(cfg["adapter_path"], "adapters.safetensors")
    if os.path.exists(done) and os.path.exists(weights):
        assert json.load(open(done))["adapter_sha256"] == sha256(weights)
        return
    shutil.rmtree(cfg["adapter_path"], ignore_errors=True)
    os.makedirs(raw, exist_ok=True)
    cfg_path = os.path.join(raw, "lora.yaml")
    write_json(cfg_path, cfg)          # JSON is valid YAML
    say(f"train {fold}")
    t = time.time()
    with open(os.path.join(raw, "train.log"), "w") as log:
        p = subprocess.Popen([sys.executable, "-m", "mlx_lm", "lora", "-c", cfg_path], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, env={**os.environ, "NO_COLOR": "1", "TERM": "dumb"})
        for line in p.stdout:
            log.write(line)
            log.flush()
            if "val" in line.lower() or "error" in line.lower():
                print("   ", line.rstrip()[:160], flush=True)
        assert p.wait() == 0, f"training {fold} failed, see {raw}/train.log"
    write_json(done, {"fold": fold, "seed": TRAIN_SEED, "iters": iters, "seconds": round(time.time() - t, 1),
                      "adapter_sha256": sha256(weights), "model": SMALL, "model_revision": revision(SMALL),
                      "versions": versions(), "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z")})


def small(fold):
    raw = os.path.join(RAW, "small", fold)
    train(fold)
    if all(os.path.exists(os.path.join(raw, p + ".jsonl")) for p in ("test", "valid")):
        return
    from generate import Generator, predict
    t = time.time()
    gen = Generator(SMALL, os.path.join(ADAPTERS, fold))
    for part in ("valid", "test"):
        # every model answers all validation requests, the hidden kind's too; the threshold uses only its own
        predict(gen, read_jsonl(os.path.join(DATA, part + ".jsonl")), os.path.join(raw, part + ".jsonl"),
                label=f"{fold} {part}")
    write_json(os.path.join(raw, "predict.json"), {"seconds": round(time.time() - t, 1), "dtype": "float32",
               "batch": 32, "decoding": "greedy", "versions": versions()})


def repeat():
    out = os.path.join(RAW, "repeat", "all.jsonl")
    if os.path.exists(out):
        return
    from generate import Generator, predict
    predict(Generator(SMALL, os.path.join(ADAPTERS, "all")), read_jsonl(os.path.join(DATA, "test.jsonl")), out,
            label="repeat", max_batches=2)


def big(limit=None):
    todo = [k for k in KINDS if not os.path.exists(os.path.join(RAW, "big", "hide_" + k, "test.jsonl"))]
    if not todo:
        return
    from generate import Generator, predict
    gen = Generator(BIG, float32=False)
    shots = json.load(open(os.path.join(DATA, "shots.json")))
    want = json.load(open(os.path.join(DATA, "big_requests.json")))
    test = {r["rid"]: r for r in read_jsonl(os.path.join(DATA, "test.jsonl"))}
    for k in todo:
        t, d = time.time(), os.path.join(RAW, "big", "hide_" + k)
        predict(gen, [test[r] for r in want["hide_" + k]], os.path.join(d, "test.jsonl"),
                shots=[shots[j] for j in KINDS if j != k], batch=16, label=f"big hide_{k}")
        write_json(os.path.join(d, "predict.json"), {"seconds": round(time.time() - t, 1), "model": BIG,
                   "model_revision": revision(BIG), "shots": [shots[j]["id"] for j in KINDS if j != k],
                   "batch": 16, "decoding": "greedy", "versions": versions()})
        say(f"big hide_{k} done")


def status():
    for f in FOLDS:
        d = os.path.join(RAW, "small", f)
        print(f"{f:26}", *(f"{n}:{'yes' if os.path.exists(os.path.join(d, n)) else '-'}"
                           for n in ("train.json", "valid.jsonl", "test.jsonl")),
              "" if f == "all" else f"big:{'yes' if os.path.exists(os.path.join(RAW, 'big', f, 'test.jsonl')) else '-'}")
    print("repeat", os.path.exists(os.path.join(RAW, "repeat", "all.jsonl")),
          " search", os.path.exists(os.path.join(RAW, "search.jsonl")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["all", "small", "repeat", "big", "score", "status"])
    ap.add_argument("--fold", choices=FOLDS)
    a = ap.parse_args()
    if a.stage == "status":
        return status()
    check_data()
    folds = [a.fold] if a.fold else FOLDS
    if a.stage in ("all", "small"):
        for i, f in enumerate(folds):
            small(f)
            say(f"small model {f} done ({i+1}/{len(folds)})")
            if f == "all" and a.stage == "all":
                repeat()
    if a.stage == "repeat":
        repeat()
    if a.stage in ("all", "big"):
        big()
    if a.stage in ("all", "score"):
        subprocess.run([sys.executable, os.path.join(ROOT, "code", "score.py")], check=True)
    say("finished", a.stage)


if __name__ == "__main__":
    main()
