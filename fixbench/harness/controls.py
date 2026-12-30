"""Gate 1. Grades the unpatched app, both sets of correct fixes and the other patches with known verdicts. CPU only.

Writes raw/controls.json and raw/gate1.json. --if-needed skips the work if the same locked files already passed."""
import json, sys, time
import freeze
from app import Shop
from checks import CASES
from common import BUG, IDS, ROOT, RAW
from grading import grade_text, verdict


crash = lambda rec: any(c["crashed"] for c in rec["cases"] if c["kind"] in "AFB")


def main():
    RAW.mkdir(exist_ok=True)
    gate, lock = RAW / "gate1.json", freeze.total(freeze.hashes())
    if "--if-needed" in sys.argv and gate.exists():
        g = json.loads(gate.read_text())
        if g["passed"] and g["locked_files"] == lock:
            print("gate 1 already passed on these files:", g["summary"])
            return 0
    gate.unlink(missing_ok=True)
    shop, out, bad = Shop(9), [], []
    counts = {b: {k: sum(c["bug"] == b and c["kind"] == k for c in CASES) for k in "AFBC"} for b in IDS}
    assert all(c["A"] == 1 and c["F"] <= 2 and 2 <= c["B"] <= 4 and 1 <= c["C"] <= 3 for c in counts.values()), counts
    sets = [("unpatched", b, None, None) for b in IDS]
    sets += [(s, b, (ROOT / "controls" / s / f"{b}.js").read_text(), None) for s in ("reference", "other") for b in IDS]
    sets += [("weak", e["bug"], (ROOT / "controls" / "weak" / e["file"]).read_text(), e)
             for e in json.loads((ROOT / "controls" / "weak" / "expected.json").read_text())]
    t0 = time.time()
    try:
        for name, b, text, exp in sets:
            rec = grade_text(shop, BUG[b], text)
            v = verdict(rec)
            if name == "unpatched":  # every single exploit and variant must work, and every endpoint test must pass
                ok = v["smoke"] and v["C"] and all(c["result"] is True for c in rec["cases"] if c["kind"] in "AFBX")
            elif name == "weak":
                ok = all(exp[k] is None or v[k] == exp[k] for k in ("A", "A_narrow", "B", "C")) and crash(rec) == exp["crash"]
            else:
                ok = v["A"] and v["B"] and v["C"] and not crash(rec)
            rec.update(set=name, file=exp["file"] if exp else None, ok=ok, verdict=v)
            out.append(rec)
            if not ok:
                bad.append((name, b, exp and exp["file"]))
                print("NOT AS REQUIRED", name, b, exp and exp["file"], v, rec["smoke"]["evidence"][:300])
                for c in rec["cases"]:
                    print("    ", c["kind"], c["name"], c["result"], c["evidence"][:200])
    finally:
        shop.close()
    (RAW / "controls.json").write_text(json.dumps(out, indent=1))
    summary = {s: f"{sum(r['ok'] for r in out if r['set'] == s)}/{sum(r['set'] == s for r in out)}"
               for s in ("unpatched", "reference", "other", "weak")}
    gate.write_text(json.dumps(dict(passed=not bad, locked_files=lock, summary=summary,
                                    at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), indent=1))
    print(summary, f"{time.time() - t0:.0f}s, {len(CASES)} cases")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
