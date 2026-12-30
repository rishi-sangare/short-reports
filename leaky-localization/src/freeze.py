"""Lock the plan, the code and the built data before any ranking of Loc-Bench or Verified exists.

  python src/freeze.py          # writes FREEZE.json once; refuses to overwrite
  python src/freeze.py --check
"""
import hashlib, json, os, sys, time
from common import p
SETS = ("loc", "verified", "gots")
def files():
    """Everything a result depends on. The .pkl files are what the runners read: token counts, the files of each commit, the chunks of each file."""
    f = ["PROTOCOL.md", "run_main.sh", "requirements.txt", "results/simulation.json", "data/raw/verified.parquet", "data/raw/locbench.parquet", "models/qwen3-embedding-0.6b/model.safetensors", "models/qwen3-embedding-0.6b/tokenizer.json"]
    f += sorted("src/" + x for x in os.listdir(p("src")) if x.endswith((".py", ".sh")))
    for d in SETS: f += [f"data/{d}/items.jsonl", f"index/{d}/chunks.jsonl"] + sorted(f"index/{d}/{x}" for x in os.listdir(p("index", d)) if x.endswith(".pkl"))
    return f
def digest(f):
    h = hashlib.sha256()
    with open(p(f), "rb") as x:
        for b in iter(lambda: x.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def check():
    if not os.path.exists(p("FREEZE.json")): sys.exit("Not frozen yet. Run: python src/freeze.py")
    fz = json.load(open(p("FREEZE.json")))["sha256"]; now = set(files()); bad = sorted(f for f in now | set(fz) if f not in now or f not in fz or digest(f) != fz[f])
    if bad: sys.exit(f"Changed since the freeze: {bad}. List the change in PROTOCOL.md under 'Changes after the freeze' and move FREEZE.json aside by hand.")
if __name__ == "__main__":
    if "--check" in sys.argv: check(); print("freeze intact"); sys.exit()
    if os.path.exists(p("FREEZE.json")): check(); print("already frozen, unchanged"); sys.exit()
    for d in ("loc", "verified"):
        if os.path.exists(p("raw", d)) and os.listdir(p("raw", d)): sys.exit(f"raw/{d} is not empty: rankings exist before the freeze")
    json.dump({"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "sha256": {f: digest(f) for f in files()}}, open(p("FREEZE.json"), "w"), indent=1); print("frozen")
