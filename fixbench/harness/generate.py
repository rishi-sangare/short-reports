"""Makes the patches. Needs the graphics chip, so start it through _env/gpu.

generate.py            all 540 patches (4 models x 27 bugs x 5 samples); safe to stop and start again
generate.py --smoke    3 bugs, 1 sample, other seeds, written to raw/smoke/ and never analysed; exit 4 if a model's
                       replies are not usable files (gate 0)
"""
import argparse, hashlib, platform, sys, time
import mlx.core as mx
import mlx_lm
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler
from huggingface_hub import snapshot_download
import json
import freeze
from common import BUG, BUGS, RAW, ROOT, append_jsonl, open_append, read_jsonl
from prompts import extract, messages

TEMPERATURE, MAX_TOKENS, SAMPLES = 0.7, 2048, 5  # no top-p, top-k, min-p or repetition penalty


def seed_for(model, bug, sample, tag="main"):
    return int(hashlib.sha256(f"fixbench|{tag}|{model}|{bug}|{sample}".encode()).hexdigest()[:8], 16)


def usable(p):
    """A reply that ended by itself and holds a whole route file."""
    return p["finish"] == "stop" and "module.exports" in p["patch"] and "register" in p["patch"] and "<think>" not in p["patch"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--is-done", action="store_true", help="exit 0 if nothing is left to make; loads no model")
    ap.add_argument("--models", help="comma-separated keys from models.json; default all")
    args = ap.parse_args()
    freeze.check()
    out_dir = RAW / "smoke" if args.smoke else RAW
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "patches.jsonl"
    bugs = [BUG[b] for b in ("V05", "V13", "V20")] if args.smoke else BUGS
    samples = 1 if args.smoke else SAMPLES
    tag = "smoke" if args.smoke else "main"
    models = json.loads((ROOT / "harness" / "models.json").read_text())
    if args.models:
        models = [m for m in models if m["key"] in args.models.split(",")]
    done = {(r["model"], r["bug"], r["sample"]) for r in read_jsonl(path)}
    # one sample of every bug first, so a stopped run is still balanced over bugs
    todo = {m["key"]: [(b, s) for s in range(samples) for b in bugs if (m["key"], b["id"], s) not in done] for m in models}
    if args.is_done:
        sys.exit(1 if any(todo.values()) else 0)
    total, n, t0 = sum(map(len, todo.values())), 0, time.time()
    print(f"{len(done)} done, {total} to make", flush=True)
    with open_append(path) as f:
        for m in models:
            if not todo[m["key"]]:
                continue
            t = time.time()
            model, tok = load(snapshot_download(m["repo"], revision=m["revision"], local_files_only=True))
            print(f"{m['key']} loaded in {time.time() - t:.0f}s", flush=True)
            sampler = make_sampler(temp=TEMPERATURE)
            for bug, s in todo[m["key"]]:
                ids = tok.apply_chat_template(messages(bug), add_generation_prompt=True, enable_thinking=False)
                seed = seed_for(m["key"], bug["id"], s, tag)
                mx.random.seed(seed)
                t, text, last = time.time(), "", None
                for r in stream_generate(model, tok, ids, max_tokens=MAX_TOKENS, sampler=sampler):
                    text += r.text
                    last = r
                n += 1
                append_jsonl(f, dict(
                    model=m["key"], repo=m["repo"], revision=m["revision"], bug=bug["id"], sample=s, seed=seed,
                    temperature=TEMPERATURE, max_tokens=MAX_TOKENS, raw=text, patch=extract(text),
                    prompt_sha=hashlib.sha256(json.dumps(messages(bug)).encode()).hexdigest()[:16],
                    prompt_tokens=len(ids), output_tokens=last.generation_tokens, finish=last.finish_reason,
                    seconds=round(time.time() - t, 2), at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    mlx=mx.__version__, mlx_lm=mlx_lm.__version__, macos=platform.mac_ver()[0]))
                el = time.time() - t0
                print(f"[{n}/{total}] {m['key']} {bug['id']} s{s} {last.generation_tokens} tok {last.finish_reason} "
                      f"{time.time() - t:.1f}s, about {el / n * (total - n) / 60:.0f} min left", flush=True)
            del model, tok
            mx.clear_cache()
    if args.smoke:
        for m in models:
            got = [usable(p) for p in read_jsonl(path) if p["model"] == m["key"]]
            print(f"gate 0, {m['key']}: {sum(got)} of {len(got)} trial replies are whole files")
            if len(got) != len(bugs) or sum(got) < 2:
                sys.exit(4)
    print("all patches made")


if __name__ == "__main__":
    sys.exit(main())
