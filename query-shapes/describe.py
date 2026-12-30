"""Write the plain-English requests with a local model. Needs the GPU:

  ../_env/gpu ../_env/.venv/bin/python describe.py [--max-minutes M] [--smoke N]

Resumable: every raw answer is appended to data/requests_raw.jsonl with its
seed and attempt number. Each cell is worked through in order until enough
checked requests exist, so the model never sees which arm a row will go to.
"""
import argparse, collections, json, time
from build import HERE, OLD, accepted, cells, cell_rows, load

MODEL = "mlx-community/Qwen2.5-7B-Instruct-4bit"
SEED, BATCH, ATTEMPTS = 20261230, 32, 4
PROMPT = """A developer wants to search code. The search must do all of this, and nothing else:
{constraints}

Write two requests the developer might type:
1. a short one, like a search box (3 to 12 words)
2. a natural question or instruction (10 to 30 words)
Each request must state every point above in plain words and must not add any other condition.
Copy every name, file name, directory and error text exactly, letter for letter. Do not explain what a name means.
Put error text in double quotes. Do not use search operators or symbols such as repo: or file:.
Answer with exactly two lines, "1. <request>" and "2. <request>"."""


def todo(qs, raws, spare):
    """Next (query, attempt) pairs: only as many as the cells still need."""
    got = accepted(qs, raws)
    tries = collections.Counter(r["id"] for r in raws)
    out = []
    for frame, side, want in cells():
        es = [e for e in qs if e["frame"] == frame and e["side"] == side]
        both = frame in OLD and side == "train"
        goal = want + spare(want)
        have = len(cell_rows([e["id"] for e in es], got, both))
        fresh = [e for e in es if not tries[e["id"]]]
        retry = sorted((e for e in es if 0 < tries[e["id"]] < ATTEMPTS and len(got.get(e["id"], {})) < (2 if both else 1)), key=lambda e: tries[e["id"]])
        if have < goal:
            n = (goal - have + 1) // 2 if both else goal - have
            out += [(e, tries[e["id"]]) for e in (fresh + retry)[: n]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-minutes", type=float, default=0)
    ap.add_argument("--smoke", type=int, default=0, help="only this many queries per cell, written to raw/smoke_requests.jsonl")
    a = ap.parse_args()
    import mlx.core as mx
    from mlx_lm import batch_generate, load as load_model
    from mlx_lm.sample_utils import make_sampler
    t0 = time.time()
    qs = load(HERE + "/data/queries.jsonl")
    path = HERE + ("/raw/smoke_requests.jsonl" if a.smoke else "/data/requests_raw.jsonl")
    raws = load(path)
    model, tok = load_model(MODEL)
    sampler = make_sampler(temp=0.7, top_p=0.9)
    print(f"model loaded in {time.time()-t0:.0f}s", flush=True)
    with open(path, "a") as out:
        while True:
            if a.smoke:
                n, work = collections.Counter(), []
                done = {r["id"] for r in raws}
                for e in qs:
                    n[e["frame"], e["side"]] += 1
                    if n[e["frame"], e["side"]] <= a.smoke and e["id"] not in done:
                        work.append((e, 0))
            else:
                work = todo(qs, raws, lambda w: max(3, w // 20))
            if not work:
                print("all cells full or out of candidates", flush=True)
                break
            work.sort(key=lambda w: len(w[0]["constraints"]))
            print(f"{len(work)} queries to do in this pass", flush=True)
            for i in range(0, len(work), BATCH):
                part = work[i: i + BATCH]
                seed = SEED + len(raws)
                mx.random.seed(seed)
                prompts = [tok.apply_chat_template([{"role": "user", "content": PROMPT.format(constraints="\n".join("- " + c for c in e["constraints"]))}],
                                                   add_generation_prompt=True) for e, _ in part]
                t = time.time()
                resp = batch_generate(model, tok, prompts, max_tokens=140, sampler=sampler)
                for (e, att), text in zip(part, resp.texts):
                    r = {"id": e["id"], "attempt": att, "seed": seed, "raw": text, "s": round((time.time() - t) / len(part), 3)}
                    raws.append(r)
                    out.write(json.dumps(r) + "\n")
                out.flush()
                print(f"  {i+len(part)}/{len(work)}  {time.time()-t0:.0f}s", flush=True)
                if a.max_minutes and time.time() - t0 > a.max_minutes * 60:
                    print("time limit reached, run again to go on", flush=True)
                    return


if __name__ == "__main__":
    main()
