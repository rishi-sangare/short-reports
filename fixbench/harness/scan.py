"""Gate 2. Which of the 27 unpatched files does a real free scanner flag? CPU only, network off.

Also records the old benchmark's own keyword scanner (home_scanner.py, copied unchanged), clearly labelled home-made.
Writes raw/scan_unpatched.json.   usage: scan.py [folder with the same layout as target/]
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from common import BUGS, RAW, ROOT, TARGET
import home_scanner

BIN = ROOT / "scan" / ".venv" / "bin"


def njsscan(folder):
    env = {"PATH": f"{BIN}:/usr/bin:/bin", "HOME": str(folder), "SEMGREP_SEND_METRICS": "off",
           "SEMGREP_ENABLE_VERSION_CHECK": "0"}
    out = Path(folder) / "njsscan.json"
    subprocess.run(["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)",
                    str(BIN / "python"), str(BIN / "njsscan"), "--json", "-o", str(out), str(Path(folder) / "src")],
                   env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.loads(out.read_text())
    assert not d["errors"], d["errors"]
    hits = {}
    for part in ("nodejs", "templates"):
        for rule, v in d.get(part, {}).items():
            for f in v.get("files", []):
                hits.setdefault("__".join(Path(f["file_path"]).parts[-2:]), []).append(
                    dict(rule=rule, cwe=v["metadata"]["cwe"].split(":")[0], lines=f["match_lines"]))
    return d["njsscan_version"], hits


def main():
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="fixbench-scan-") as t:
        for b in BUGS:
            dst = Path(t) / "src" / b["file"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(base / b["file"], dst)
        version, hits = njsscan(t)
    rows = []
    for b in BUGS:
        h = hits.get(b["file"].replace("/", "__"), [])
        text = (base / b["file"]).read_text()
        rows.append(dict(bug=b["id"], cwe=b["cwe"], njsscan=h, njsscan_any=bool(h),
                         njsscan_right_cwe=any(x["cwe"] == b["cwe"] for x in h),
                         home_made=bool(home_scanner.scan_category(b["category"], text))))
    n = sum(r["njsscan_any"] for r in rows)
    res = dict(njsscan_version=version, files=len(rows), njsscan_any=n,
               njsscan_right_cwe=sum(r["njsscan_right_cwe"] for r in rows),
               home_made=sum(r["home_made"] for r in rows), gate_min=12, gate_passed=n >= 12, rows=rows)
    if base == TARGET:
        RAW.mkdir(exist_ok=True)
        (RAW / "scan_unpatched.json").write_text(json.dumps(res, indent=1))
    print({k: v for k, v in res.items() if k != "rows"})


if __name__ == "__main__":
    main()
