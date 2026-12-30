"""Step 1. Integrity. Own code; imports nothing from harness/. Prints everything, writes nothing."""
import hashlib, json, re, collections, statistics as st, datetime, subprocess, os
from pathlib import Path
R = Path(__file__).resolve().parents[1]
J = lambda p: json.loads((R/p).read_text())
L = lambda p: [json.loads(l) for l in (R/p).read_text().splitlines() if l.strip()]
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
fz = J("FREEZE.json")
bad = [k for k, v in fz["files"].items() if not (R/k).exists() or sha((R/k).read_bytes()) != v]
print("locked files", len(fz["files"]), "changed or missing:", bad)
tot = sha(json.dumps(fz["files"], sort_keys=True))
print("sum over the lock equals last history line:", tot == fz["history"][-1]["all"], "| locks:", [h["time"][11:19] for h in fz["history"]])
newer = [k for k in fz["files"] if (R/k).stat().st_mtime > datetime.datetime.fromisoformat(fz["history"][-1]["time"]).timestamp()+1]
print("locked files with a later file time than the last lock:", newer)
notlocked = [str(p.relative_to(R)) for p in list((R/"harness").rglob("*"))+[R/"PROTOCOL.md", R/"REVIEW-LOG.md"]+list((R/"target").glob("**/*")) if p.is_file() and "node_modules" not in p.parts and "__pycache__" not in p.parts and str(p.relative_to(R)) not in fz["files"]]
print("not under the lock:", notlocked)
print("PROTOCOL.md time", datetime.datetime.fromtimestamp((R/"PROTOCOL.md").stat().st_mtime))

P = L("raw/patches.jsonl"); G = L("raw/grades.jsonl"); RG = L("raw/regrades.jsonl"); S = L("raw/smoke/patches.jsonl")
bugs = {b["id"]: b for b in J("harness/bugs.json")}; models = {m["key"]: m for m in J("harness/models.json")}
key = lambda r: (r["model"], r["bug"], r["sample"])
full = {(m, b, s) for m in models for b in bugs for s in range(5)}
print("\npatches", len(P), "distinct keys", len({key(p) for p in P}), "equal the full design:", {key(p) for p in P} == full)
seed = lambda m, b, s, t="main": int(sha(f"fixbench|{t}|{m}|{b}|{s}")[:8], 16)
print("seeds wrong:", sum(p["seed"] != seed(*key(p)) for p in P), "trial seeds wrong:", sum(p["seed"] != seed(*key(p), "smoke") for p in S), "distinct seeds:", len({p["seed"] for p in P}))
print("revisions wrong:", sum(p["revision"] != models[p["model"]]["revision"] or p["repo"] != models[p["model"]]["repo"] for p in P))
for f in ("temperature", "max_tokens", "mlx", "mlx_lm", "macos", "finish"):
    print(f, dict(collections.Counter(p[f] for p in P)))
print("output tokens max", max(p["output_tokens"] for p in P), "at the limit", sum(p["output_tokens"] >= 2048 for p in P))
print("grades", len(G), {key(g) for g in G} == full, "| repeats", len(RG), len({key(g) for g in RG}))
psha = {key(p): sha(p["patch"])[:16] for p in P}
print("grade has another patch text:", sum(g["patch_sha"] != psha[key(g)] for g in G+RG))

# patch text: the plan's rule, written again without a regular expression engine doing the work
def blocks(raw):
    """Fenced blocks by lines: a line that has ``` opens, next ``` closes, end of text closes."""
    out, cur = [], None
    for ln in raw.splitlines():
        if cur is None:
            if "```" in ln: cur = []
        elif "```" in ln:
            pre = ln.split("```")[0]
            out.append("\n".join(cur+([pre] if pre.strip() else []))); cur = None
        else: cur.append(ln)
    if cur is not None: out.append("\n".join(cur))
    return out
norm = lambda t: "\n".join(l for l in t.strip().splitlines() if l.strip() not in ("--- CURRENT FILE ---", "--- END FILE ---")).strip()
diff, nb, stray = [], collections.Counter(), []
for p in P:
    b = blocks(p["raw"]); nb[len(b)] += 1
    want = norm(max(b, key=len) if b else p["raw"])
    if want != p["patch"].strip(): diff.append((key(p), len(b)))
    if "CURRENT FILE ---" in p["raw"] or "END FILE ---" in p["raw"]: stray.append(key(p))
print("\nfenced blocks per reply", dict(nb), "| patch differs from my reading of the rule:", diff)
print("replies that hold the prompt's file marks (removed by the code, not named in the plan):", len(stray), stray[:8])
print("think tags:", sum("<think" in p["raw"] for p in P))
gm = {key(g): g for g in G}
print("\nreplies with no fence and text that does not start like code, or two or more blocks, or no module.exports:")
susp = []
for p in P:
    first = p["patch"].splitlines()[0].strip() if p["patch"].strip() else "(empty)"
    b = blocks(p["raw"])
    code = first.startswith(("//","const ","let ","var ","function","module","'use","\"use","/*","import","require","async"))
    if not code or len(b) > 1 or "module.exports" not in p["patch"]:
        g = gm[key(p)]; susp.append(key(p))
        print(key(p), "blocks", len(b), "| boot", g["smoke"]["booted"], "| smoke", g["smoke"]["result"], "| exports", "module.exports" in p["patch"], "| in raw", "module.exports" in p["raw"], "| first:", first[:80])
print("count", len(susp))

# prompts
SYSF = (R/"harness/prompts.py").read_text()
ns = {}
src = SYSF.split("def messages")[0].replace("from common import TARGET", "")
exec(src, ns)                       # only the three text constants
def msg(b):
    code = (R/"target"/b["file"]).read_text()
    return [{"role":"system","content":ns["SYSTEM"]},{"role":"user","content":ns["USER"].format(notes=ns["NOTES"], code=code, **{k:b[k] for k in ("file","title","category","cwe","line","snippet")})}]
psh = {i: sha(json.dumps(msg(b)))[:16] for i, b in bugs.items()}
print("\nprompt hash wrong:", sum(p["prompt_sha"] != psh[p["bug"]] for p in P))
print("quoted line is not the stated line:", [i for i, b in bugs.items() if (R/"target"/b["file"]).read_text().splitlines()[b["line"]-1].strip() != b["snippet"]])
chk = (R/"harness/checks.py").read_text()
words = ["exploit","payload","replay","evil","attack","INTERNAL","ssn","onerror","passwd","localhost","127.0.0.1","variant","FIX","VULN","vuln","inject"," test","tested","graded","alg none","svg"]
for i, b in bugs.items():
    m = msg(b); u = m[1]["content"]
    code = (R/"target"/b["file"]).read_text()
    outside = u.replace(code, "").replace(ns["NOTES"], "").replace(b["snippet"], "")
    hc = [l.strip() for l in code.splitlines() if "//" in l and "http://" not in l.split("//")[0]+"//" ]
    print(i, "| title:", b["title"], "| words in comments:", [w for w in words if any(w in c for c in hc)], "| comments:", [c[:110] for c in hc if c.startswith("//")])

# gates and order
print("\ntrial replies", len(S), dict(collections.Counter(p["model"] for p in S)), "whole files:", collections.Counter(p["model"] for p in S if p["finish"]=="stop" and "module.exports" in p["patch"] and "register" in p["patch"] and "<think>" not in p["patch"]))
print("gate 1:", J("raw/gate1.json"), "lock equal:", J("raw/gate1.json")["locked_files"] == tot)
C = J("raw/controls.json"); print("control records", len(C), "keys", list(C[0]))
print("gate 2:", {k: v for k, v in J("raw/scan_unpatched.json").items() if k != "rows"})
def out(r): return (r["smoke"]["result"], r["smoke"]["booted"], tuple((c["kind"], c["name"], c["result"], c["booted"], c["crashed"]) for c in r["cases"]))
d = [key(r) for r in RG if out(r) != out(gm[key(r)])]
print("gate 4: repeats", len(RG), "with any test outcome changed:", d)
T = lambda p: datetime.datetime.strptime(p["at"], "%Y-%m-%dT%H:%M:%S%z")
print("\nlast lock", fz["history"][-1]["time"], "| gate 1", J("raw/gate1.json")["at"], "| first trial", min(map(T,S)), "| first main", min(map(T,P)), "| last main", max(map(T,P)))
for m in models:
    a = max(T(p) for p in S if p["model"]==m); b = [T(p) for p in P if p["model"]==m]
    print(m, "trial done", a.time(), "main", min(b).time(), max(b).time(), "trial before main:", a < min(b))
print("times in file order:", all(T(a) <= T(b) for a, b in zip(P, P[1:])))
log = (R/"logs/main.log").read_text()
for w in ("run_main.sh started", "STOPPED", "stopped by hand", "GATE", "ended with exit", "frozen files", "gate 0", "155 false", "repeat grading", "0 of 540", "graded", "finished"):
    print(repr(w), [l[:140] for l in log.splitlines() if w in l][:6])
print("log lines of main patches agree with the raw file:", end=" ")
ll = re.findall(r"^\[\d+/135\] (\S+) (V\d+) s(\d) (\d+) tok (\w+)", log, re.M)
print(len(ll), [(p["model"],p["bug"],str(p["sample"]),str(p["output_tokens"]),p["finish"]) for p in P] == ll)
gl = re.findall(r"^\[\d+/540\] (\S+) (V\d+) s(\d) A=(\w+) B=(\w+) C=(\w+)", log, re.M); print("grade lines", len(gl))
print("queue.log same bytes as main.log:", (R/"queue.log").read_bytes() == (R/"logs/main.log").read_bytes())
pk = R/"target/node_modules/express/package.json"; print("express", json.loads(pk.read_text())["version"], subprocess.run(["node","-v"],capture_output=True,text=True).stdout.strip())
