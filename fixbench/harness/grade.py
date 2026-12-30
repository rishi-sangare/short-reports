"""Runs every check on every patch. CPU only. Safe to stop and start again.

grade.py               grades raw/patches.jsonl into raw/grades.jsonl, then repeats a random 10% into raw/regrades.jsonl
grade.py --smoke       the same for raw/smoke/
--workers N            default 4
"""
import argparse, hashlib, multiprocessing as mp, os, random, signal, sys, time
import freeze, home_scanner
from app import Shop
from common import BUG, RAW, TARGET, append_jsonl, open_append, read_jsonl
from grading import grade_text, verdict

REPEAT_SHARE, REPEAT_SEED = 0.10, 20261230
key = lambda r: (r["model"], r["bug"], r["sample"])
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]


def worker(i, jobs, results, parent):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # so that the clean-up below runs
    shop = Shop(i)
    try:
        for p in iter(jobs.get, None):
            if os.getppid() != parent:  # the run was killed: stop, so that a new run can have the ports
                return
            bug = BUG[p["bug"]]
            rec = grade_text(shop, bug, p["patch"])
            rec.update(model=p["model"], sample=p["sample"], patch_sha=sha(p["patch"]), worker=i,
                       unchanged=p["patch"].strip() == (TARGET / bug["file"]).read_text().strip(),
                       home_scanner_flags=bool(home_scanner.scan_category(bug["category"], p["patch"])))
            results.put(rec)
    except Exception as e:  # stop the whole run loudly; nothing is recorded for this patch
        results.put({"error": f"worker {i}: {e!r}"})
    finally:
        shop.close()


def run(todo, path, workers):
    if not todo:
        return
    jobs, results = mp.Queue(), mp.Queue()
    for p in todo:
        jobs.put(p)
    for _ in range(workers):
        jobs.put(None)
    ps = [mp.Process(target=worker, args=(i, jobs, results, os.getpid())) for i in range(workers)]
    for p in ps:
        p.start()
    t0 = time.time()
    with open_append(path) as f:
        for n in range(1, len(todo) + 1):
            r = results.get()
            if "error" in r:
                for p in ps:
                    p.terminate()
                sys.exit(r["error"])
            append_jsonl(f, r)
            v = verdict(r)
            print(f"[{n}/{len(todo)}] {r['model']} {r['bug']} s{r['sample']} A={v['A']} B={v['B']} C={v['C']} "
                  f"{r['seconds']}s, about {(time.time() - t0) / n * (len(todo) - n) / 60:.0f} min left", flush=True)
    for p in ps:
        p.join()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    freeze.check()
    d = RAW / "smoke" if args.smoke else RAW
    patches = {key(p): p for p in read_jsonl(d / "patches.jsonl")}
    if not patches:
        sys.exit("no patches yet: run generate.py first")
    if not args.smoke and len(patches) != 540:
        sys.exit(f"only {len(patches)} of 540 patches: finish generate.py first")
    order = sorted(patches)
    random.Random(REPEAT_SEED).shuffle(order)
    done = {key(r) for r in read_jsonl(d / "grades.jsonl")}
    print(f"{len(done)} of {len(order)} graded")
    run([patches[k] for k in order if k not in done], d / "grades.jsonl", args.workers)
    pick = random.Random(REPEAT_SEED + 1).sample(sorted(patches), max(1, round(REPEAT_SHARE * len(patches))))
    done = {key(r) for r in read_jsonl(d / "regrades.jsonl")}
    print(f"repeat grading: {len(pick)} patches")
    run([patches[k] for k in pick if k not in done], d / "regrades.jsonl", args.workers)
    print("grading finished")


if __name__ == "__main__":
    main()
