"""Step 4. Runs the study's own grader again (harness/grading.py through harness/app.py and its macOS sandbox, the study's ports)
on 60 random patches that gate 4 did not repeat (seed 515151) and on every 'still exploitable' patch. Two workers.
Also (after the run, not planned): the replies the study could not read because of a line such as '--- CORRECTED FILE ---', graded once
more with only that line taken away. Writes only recheck/regrade_raw.jsonl."""
import sys, json, random, multiprocessing as mp, time
from pathlib import Path
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R/"harness"))
import recompute as Q
SEED = 515151
def picks():
    done = {Q.key(r) for r in Q.L("raw/regrades.jsonl")}
    rnd = random.Random(SEED).sample(sorted(k for k in Q.G if k not in done), 60)
    op = sorted(k for k, g in Q.G.items() if Q.judge(g) == "open")
    head = []
    for k, p in sorted(Q.P.items()):
        ls = p["patch"].splitlines()
        if ls and ls[0].strip().startswith("---") and ls[0].strip().endswith("---"):
            head.append((k, "\n".join(l for l in ls if not (l.strip().startswith("---") and l.strip().endswith("---"))).strip()+"\n"))
    return rnd, op, head
def work(i, jobs, out):
    from app import Shop
    from common import BUG
    from grading import grade_text
    s = Shop(i)
    try:
        for tag, k, text in iter(jobs.get, None): out.put((tag, k, grade_text(s, BUG[k[1]], text)))
    finally: s.close()
def main():
    rnd, op, head = picks(); todo = [("again", k, Q.P[k]["patch"]) for k in dict.fromkeys(rnd+op)]+[("marker line removed", k, t) for k, t in head]
    print("random", len(rnd), "open", len(op), "both lists", len(set(rnd)&set(op)), "with marker line", len(head)); t0 = time.time()
    jobs, out = mp.Queue(), mp.Queue()
    for j in todo+[None, None]: jobs.put(j)
    ps = [mp.Process(target=work, args=(i, jobs, out)) for i in range(2)]; [p.start() for p in ps]
    with open(R/"recheck/regrade_raw.jsonl", "w") as f:
        for _ in todo:
            tag, k, rec = out.get(timeout=120); rec.update(tag=tag, model=k[0], sample=k[2]); f.write(json.dumps(rec)+"\n")
    [p.join() for p in ps]; print("seconds", round(time.time()-t0))
if __name__ == "__main__": main()
