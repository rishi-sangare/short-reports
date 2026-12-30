"""Smoke test of the whole path: run_main.sh from start to end, on a tiny copy in scratch/smoke. No Loc-Bench or Verified ranking is made.
The three sets of the copy are all the same 41 open Go/TypeScript issues (gin, hono, cobra), under three names.

  .venv/bin/python tests/smoke.py          # uses the GPU lock through run_main.sh, about 1 minute; removes the copy at the end
"""
import json, os, pickle, shutil, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = f"{ROOT}/scratch/smoke"; sys.path.insert(0, f"{ROOT}/src")
from common import read_jsonl, write_jsonl
KEEP = {"gin", "hono", "cobra"}
shutil.rmtree(f"{ROOT}/scratch", ignore_errors=True); os.makedirs(S); os.makedirs(f"{S}/results"); os.makedirs(f"{S}/repos/loc")
shutil.copytree(f"{ROOT}/src", f"{S}/src", ignore=shutil.ignore_patterns("__pycache__"))
for f in ("run_main.sh", "PROTOCOL.md", "requirements.txt"): shutil.copy(f"{ROOT}/{f}", S)
open(f"{S}/results/simulation.json", "w").write("{}")
for f in (".venv", "models"): os.symlink(f"{ROOT}/{f}", f"{S}/{f}")
os.symlink(f"{ROOT}/../_env", f"{ROOT}/scratch/_env")                      # run_main.sh looks for ../_env/gpu
items = [i for i in read_jsonl(f"{ROOT}/data/gots/items.jsonl") if i["repo"] in KEEP]; cor = pickle.load(open(f"{ROOT}/index/gots/corpora.pkl", "rb")); fc = pickle.load(open(f"{ROOT}/index/gots/filechunks.pkl", "rb"))
fc = {k: v for k, v in fc.items() if k[0] in KEEP}; hs = {h for v in fc.values() for h in v}; ch = [c for c in read_jsonl(f"{ROOT}/index/gots/chunks.jsonl") if c["h"] in hs]
os.makedirs(f"{S}/data/raw"); [open(f"{S}/data/raw/{f}", "w").write("x") for f in ("verified.parquet", "locbench.parquet")]
for d in ("loc", "verified", "gots"):
    os.makedirs(f"{S}/data/{d}"); os.makedirs(f"{S}/index/{d}"); write_jsonl(f"{S}/data/{d}/items.jsonl", items); write_jsonl(f"{S}/index/{d}/chunks.jsonl", ch if d != "loc" else [])
    for r in KEEP: shutil.copy(f"{ROOT}/index/gots/{r}.pkl", f"{S}/index/{d}/")
    pickle.dump({i["id"]: cor[i["id"]] for i in items}, open(f"{S}/index/{d}/corpora.pkl", "wb")); pickle.dump(fc, open(f"{S}/index/{d}/filechunks.pkl", "wb"))
for r in KEEP:
    for x in ("repos", "repos/loc"): os.symlink(os.path.expanduser(f"~/Work/sleuth/data/repos/{r}"), f"{S}/{x}/{r}.git")
def run(): t = time.time(); r = subprocess.run(["bash", "run_main.sh"], cwd=S, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr, time.time() - t
print(len(items), "issues", len(ch), "chunks")
rc, out, err, t = run(); assert rc == 4 and "GATE FAILED: loc:named_issues" in out and not os.path.exists(f"{S}/index/verified/vec"), (rc, out[-1500:], err[-1500:]); print(f"1. too few issues: stopped at the gate before the GPU, exit 4, {t:.0f}s")
f = f"{S}/src/analyze.py"; x = open(f).read(); y = x.replace('"named_issues_min": 60, "other_issues_min": 100', '"named_issues_min": 5, "other_issues_min": 5'); assert x != y; open(f, "w").write(y)
rc, out, err, t = run(); assert rc and "Changed since the freeze" in out + err, (rc, out[-800:]); print("2. a changed file: refused")
os.remove(f"{S}/FREEZE.json"); shutil.rmtree(f"{S}/raw"); rc, out, err, t = run(); assert rc == 0 and "MAIN RUN DONE" in out, (rc, out[-3000:], err[-2000:]); print(f"3. whole path finished, {t:.0f}s"); print("\n".join(l for l in out.splitlines() if "tokens" in l or "[gpu]" in l or "model card" in l or "cosine" in l))
a = open(f"{S}/results/results.json").read(); R = json.loads(a); assert set(R["sets"]["verified"]["main"]) == {"bm25", "dense", "hybrid"} and R["primary"]["reads_as"]
os.remove(f"{S}/index/gots/vec/chunk_0001.npy"); L = open(f"{S}/raw/loc/bm25.jsonl").read(); open(f"{S}/raw/loc/bm25.jsonl", "w").write(L[:len(L) * 2 // 3])     # as if stopped half way
rc, out, err, t = run(); assert rc == 0 and "chunk 1/1 shards" in out and "dropped a broken line" in out and open(f"{S}/results/results.json").read() == a, (rc, out[-2000:]); print(f"4. stopped half way and started again: same results, {t:.0f}s")
if "--keep" not in sys.argv: shutil.rmtree(f"{ROOT}/scratch")
print("SMOKE OK")
