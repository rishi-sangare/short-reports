"""The request writer's work list, with a stand-in for the model that fails one time in five."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import HERE, accepted, cell_rows, cells, load, OLD
from describe import todo
from test_dry_run import request

rng, qs, raws, passes = random.Random(0), load(HERE + "/data/queries.jsonl"), [], 0
while True:
    work = todo(qs, raws, lambda w: max(3, w // 20))
    if not work:
        break
    passes += 1
    for e, att in work:
        t = [request(e, k) if rng.random() < 0.8 else "sorry" for k in (1, 2)]
        raws.append({"id": e["id"], "attempt": att, "raw": f"1. {t[0]}\n2. {t[1]}"})
got = accepted(qs, raws)
for frame, side, want in cells():
    ids = [e["id"] for e in qs if e["frame"] == frame and e["side"] == side]
    assert len(cell_rows(ids, got, frame in OLD and side == "train")) >= want, (frame, side)
print(f"ok: every cell filled with {len(raws)} model answers in {passes} passes")
