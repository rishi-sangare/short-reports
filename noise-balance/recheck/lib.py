"""Own loaders for the independent recheck. Imports nothing from the study's code."""
import json, glob, os, hashlib
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CL=["World","Sports","Business","Sci/Tech"]
def jl(p):
    with open(p,encoding="utf8") as f: return [json.loads(x) for x in f if x.strip()]
def js(p):
    with open(p,encoding="utf8") as f: return json.load(f)
def read_literal(raw):
    """plan text, literally: one of the four labels at the start of the answer, any letter case; else None"""
    t=raw.strip().lower()
    for c in CL:
        if t.startswith(c.lower()): return c
    return None
def read(raw):
    """first report's rule as seen in its saved readings ("Scitech" was read as Sci/Tech): "sci" at the start is enough"""
    return "Sci/Tech" if raw.strip().lower().startswith("sci") else read_literal(raw)
def sha(b): return hashlib.sha256(b).hexdigest()
def fsha(p):
    with open(p,"rb") as f: return sha(f.read())
def judge(d):
    parts=sorted(glob.glob(f"{R}/judge/{d}/part_*.jsonl"),key=lambda p:int(p.split("_")[-1][:-6]))
    return [x for p in parts for x in jl(p)]
DES=[js(f"{R}/design/block_{b:02d}.json") for b in range(15)]
TEST=js(f"{R}/design/test.json")
SETS=[js(f"{R}/sets/block_{b:02d}.json") for b in range(15)]
RUNS=[f"b{b:02d}_{c}" for b in range(15) for c in (("F","B","C","D") if b<10 else ("B","C"))]
