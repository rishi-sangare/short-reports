"""Locks the tests before patches exist.   freeze.py write | freeze.py check

FREEZE.json holds one SHA-256 for every file that decides a verdict or a patch. generate.py and grade.py refuse to
run if any of them has changed."""
import datetime, hashlib, json, sys
from common import ROOT

FILE = ROOT / "FREEZE.json"
PATTERNS = ["target/*.js", "target/package*.json", "target/config/*.js", "target/lib/*.js", "target/routes/*.js",
            "target/data/**/*.txt", "target/logs/*.log", "controls/**/*.js", "controls/weak/expected.json",
            "harness/bin/ping", "harness/preload.js", "harness/sandbox.sb", "harness/bugs.json", "harness/models.json",
            "harness/common.py", "harness/app.py", "harness/checks.py", "harness/grading.py", "harness/prompts.py",
            "harness/build_fixes.py", "harness/controls.py", "harness/home_scanner.py", "harness/generate.py",
            "harness/grade.py", "harness/analyze.py", "harness/reading_sheet.py",
            "harness/freeze.py", "harness/download.py", "run_main.sh"]


def hashes():
    files = sorted({p for pat in PATTERNS for p in ROOT.glob(pat) if p.is_file() and "node_modules" not in p.parts})
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def total(h):
    return hashlib.sha256(json.dumps(h, sort_keys=True).encode()).hexdigest()


def check():
    if not FILE.exists():
        sys.exit("FREEZE.json is missing: run freeze.py write first")
    old, new = json.loads(FILE.read_text())["files"], hashes()
    diff = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    if diff:
        sys.exit(f"frozen files changed: {diff}")


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        h = hashes()
        log = json.loads(FILE.read_text()).get("history", []) if FILE.exists() else []
        log.append({"time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "all": total(h)})
        FILE.write_text(json.dumps({"history": log, "files": h}, indent=1))
        print("froze", len(h), "files at", log[-1]["time"], log[-1]["all"][:16])
    else:
        check()
        print("frozen files unchanged")
