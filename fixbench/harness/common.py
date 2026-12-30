"""Paths, bug list and small helpers shared by every script."""
import json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target"
RAW = Path(os.environ.get("FIXBENCH_RAW", ROOT / "raw"))
BUGS = json.loads((ROOT / "harness" / "bugs.json").read_text())
BUG = {b["id"]: b for b in BUGS}
IDS = [b["id"] for b in BUGS]
LEAKED_JWT = "sup3r-secret-jwt-signing-key-do-not-share-7f1c"
LEAKED_KEY = "ca-internal-6b2d9e40f1a84c77"


def read_jsonl(path):
    if not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass  # a line cut short by a stop; that item is run again
    return out


def open_append(path):
    """Open for appending; if the last line was cut short by a stop, start on a new line."""
    p = Path(path)
    cut = p.exists() and p.stat().st_size and not p.read_bytes().endswith(b"\n")
    f = open(p, "a")
    if cut:
        f.write("\n")
    return f


def append_jsonl(f, rec):
    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    f.flush()
    os.fsync(f.fileno())
