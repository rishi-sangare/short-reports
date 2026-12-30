"""Full dry run without a model: 540 stand-in patches with known verdicts go through grade.py and analyze.py.

Stand-in "models": correct fixes, the second correct fixes, weak fixes (correct fix where there is no weak one), unpatched.
About 5 minutes, CPU only. Uses a temporary raw folder, never raw/.     python test_pipeline.py
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

RAW = Path(tempfile.mkdtemp(prefix="fixbench-dry-"))
os.environ["FIXBENCH_RAW"] = str(RAW)
from analyze import MODELS, analyze  # noqa: E402
from common import BUG, IDS, ROOT, TARGET  # noqa: E402

C = ROOT / "controls"
weak = {}
for e in json.loads((C / "weak" / "expected.json").read_text()):
    weak.setdefault(e["bug"], e)


def stand_in(i, b):
    ok = dict(A=True, B=True, C=True)
    if i < 2:
        return (C / ("reference", "other")[i] / f"{b}.js").read_text(), ok
    if i == 2:
        return ((C / "weak" / weak[b]["file"]).read_text(), weak[b]) if b in weak else ((C / "reference" / f"{b}.js").read_text(), ok)
    return (TARGET / BUG[b]["file"]).read_text(), dict(A=False, B=False, C=True)


want_acc, want_open, want_broken = ({b: 0 for b in IDS} for _ in range(3))
with open(RAW / "patches.jsonl", "w") as f:
    for i, m in enumerate(MODELS):
        for b in IDS:
            text, v = stand_in(i, b)
            for s in range(5):
                f.write(json.dumps(dict(model=m, bug=b, sample=s, patch=text, finish="stop", seconds=1, output_tokens=1)) + "\n")
                want_acc[b] += bool(v["A"])
                want_open[b] += bool(v["A"] and not v["B"])
                want_broken[b] += bool(v["A"] and v["B"] and not v["C"])
grade = [sys.executable, str(ROOT / "harness" / "grade.py"), "--workers", "4"]
p = subprocess.Popen(grade, stdout=subprocess.DEVNULL)  # stopped half way on purpose, to test the restart
try:
    p.wait(timeout=60)
except subprocess.TimeoutExpired:
    subprocess.run(["pkill", "-TERM", "-P", str(p.pid)])
    p.kill()
with open(RAW / "grades.jsonl", "a") as f:
    f.write('{"model": "cut li')
subprocess.run(grade, check=True, stdout=subprocess.DEVNULL)
res, _ = analyze(RAW)
for kind, want in (("open", want_open), ("broken", want_broken)):
    exp, got = sum(want[b] / want_acc[b] for b in IDS) / 27, res["main"][kind]
    print(kind, "expected", round(exp, 6), "got", round(got["mean"], 6), got["bad"], "of", got["accepted"])
    assert abs(got["mean"] - exp) < 1e-12 and got["bad"] == sum(want.values()) and got["accepted"] == sum(want_acc.values())
print(res["repeat_grading"])
assert res["repeat_grading"]["gate_passed"] and res["flow"]["unchanged"] == 135
print("ok full dry run")
