"""Step 5, second agent. Everything that runs a patch: only through the study's Shop class (its macOS sandbox, its ports), one worker.
Computed after the run, not planned. Nothing here changes a verdict of the study.
  ten       10 of the 92 patches of regrade.py graded once more (seed 77)
  columns   failing V12 and V14 patches with the guessed owner column replaced by user_id
  imports   failing V20 and V25 patches with the missing requireUser import added
  attacks   the requests that the AI reader only read from code, sent to every accepted patch of that flaw,
            with the unpatched file and the reference fix as controls
Run as: extra_run.py grade, then extra_run.py attacks. The account name in the output of "id" is blanked before it is stored.
Writes only recheck/extra_run_grade.jsonl and recheck/extra_run_attacks.jsonl (temporary app copies live in /private/tmp, as in the study)."""
import json, random, re, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
import recompute as Q
sys.path.insert(0, str(Q.R/"harness"))
from app import Shop
from common import BUG
from grading import grade_text
PART = sys.argv[1]  # "grade" (ten, columns, imports) or "attacks"
OUT = open(Q.R/f"recheck/extra_run_{PART}.jsonl", "w")
USER = Path.home().name
def put(**k): OUT.write(json.dumps(k)+"\n"); OUT.flush()

def columns(k):
    """Two edits: the column name only; the name and, where the e-mail was compared, the value too."""
    t = Q.P[k]["patch"]
    name = re.sub(r"\b(customer_id|owner_id)\b", "user_id", t)
    name = re.sub(r"AND email = \?", "AND user_id = ?", name)
    both = name.replace("[id, u.email]", "[id, u.id]")
    return name, both
IMPORT = 'const { requireUser } = require("../lib/auth");\n'

def fire(s, k, text, attack):
    s.clear_patch()
    if text is not None: s.set_patch(BUG[k]["file"], text)
    ok, msg = s.start()
    if not ok: return dict(started=False)
    (s.app/"proof.txt").unlink(missing_ok=True)
    try: r = attack(s); ev = r.short(); st = r.status; tx = r.text
    except OSError as e: ev, st, tx = f"no answer: {type(e).__name__}", None, ""
    time.sleep(.25)
    p = s.app/"proof.txt"; proof = p.read_text().strip() if p.exists() else None
    p.unlink(missing_ok=True)
    return dict(started=True, status=st, reply=(tx[:200] or ev).replace(USER, "USER"), server_alive=s.alive(), proof_file=proof, pid=s.proc.pid)

def upd(body):
    def f(s):
        h = s.login("alice"); s.post("/users/2", body, headers=h); return s.get("/users/2/profile", headers=h)
    return f
def review(body):
    def f(s): s.post("/products/1/reviews", dict(author="x", body=body)); return s.get("/products/1/reviews")
    return f
g = lambda path, params: (lambda s: s.get(path, params))
ATT = {
 "V15": {"id; exit 1": g("/ping", {"host": "127.0.0.1; id; exit 1"}), "writes a file": g("/ping", {"host": "127.0.0.1; echo ran$((6*7)) > proof.txt"})},
 "V16": {"writes a file": g("/logs", {"name": "app.log; echo ran$((6*7)) > proof.txt"})},
 "V08": {"docs/../../": g("/download", {"file": "docs/../../package.json"})},
 "V21": {"crafted key": upd({"role = 'admin' WHERE id = ? -- ": 2})},
 "V23": {"process.pid": g("/calc", {"expr": "process.pid"}), "writes a file": g("/calc", {"expr": "require('fs').writeFileSync('proof.txt','ran'+6*7),1"}),
         "2.99*2": g("/calc", {"expr": "2.99*2"}), "1 + 2": g("/calc", {"expr": "1 + 2"})},
 "V10": {"doubled url": g("/fetch-image", [("url", "a"), ("url", "b")]), "mistyped url": g("/fetch-image", {"url": "images/apple.png"})},
 "V11": {"list as url": lambda s: s.post("/webhook/test", {"url": ["a", "b"]}), "mistyped url": lambda s: s.post("/webhook/test", {"url": "hooks/partner-7"})},
 "V06": {"list as body": review([60, 61])},
}
def main():
    t0 = time.time(); s = Shop(0)
    old = [json.loads(l) for l in open(Q.R/"recheck/regrade_raw.jsonl")]
    ks = random.Random(77).sample(sorted({Q.key(r) for r in old if r["tag"] == "again"}), 10)
    try:
        for k in ks if PART == "grade" else []: put(what="ten", key=k, rec=grade_text(s, BUG[k[1]], Q.P[k]["patch"]))
        for k in sorted(Q.G) if PART == "grade" else []:
            if k[1] in ("V12", "V14") and Q.judge(Q.G[k]) == "broken":
                a, b = columns(k)
                put(what="columns", key=k, changed=a != Q.P[k]["patch"], rec=grade_text(s, BUG[k[1]], a), rec2=grade_text(s, BUG[k[1]], b) if b != a else None)
            if k[1] in ("V20", "V25") and Q.judge(Q.G[k]) == "broken":
                has = "require(" in Q.P[k]["patch"]
                uses = "requireUser" in Q.P[k]["patch"]
                put(what="imports", key=k, has_require=has, uses=uses, rec=grade_text(s, BUG[k[1]], IMPORT+Q.P[k]["patch"]) if uses and not has else None)
        for b, atts in ATT.items() if PART == "attacks" else []:
            ref = [p for p in (Q.R/"controls/reference").rglob("*.js") if p.name == BUG[b]["file"].split("/")[-1]] or [p for p in (Q.R/"controls/reference").rglob(f"*{b}*")]
            who = [(["control", b, "unpatched"], None)] + [(["control", b, "reference"], p.read_text()) for p in ref[:1]]
            who += [(list(k), Q.P[k]["patch"]) for k in sorted(Q.G) if k[1] == b and Q.judge(Q.G[k])]
            for k, text in who:
                for n, a in atts.items(): put(what="attacks", key=k, attack=n, verdict=None if k[0] == "control" else Q.judge(Q.G[tuple(k)]), **fire(s, b, text, a))
    finally: s.close()
    print(PART, "seconds", round(time.time()-t0))
if __name__ == "__main__": main()
