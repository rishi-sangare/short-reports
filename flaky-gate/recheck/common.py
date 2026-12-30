"""Own loader for the second calculation. Reads only raw/, data/, prompts/. Imports no study code."""
import json, pathlib, sys
sys.dont_write_bytecode = True
S = pathlib.Path(__file__).resolve().parent.parent
OUT = S / "recheck"
MAIN = json.loads((S / "data/main.json").read_text())
IDS = [c["id"] for c in MAIN]
SCEN = [(c["category"], c["scenario"]) for c in MAIN]
MAN = json.loads((S / "prompts/manifest.json").read_text())
# typed from section 4 of the protocol, not read from code
EDITS = "order-2 order-5 order-6 block-1 block-2 block-6 word-1 word-3 word-4 layout-1 layout-3 layout-4".split()
BAD = "bad-rule-1 bad-merge-1 bad-examples-1 bad-catalog-1".split()
def load(block):
    out = {}
    for p in sorted((S / "raw" / block).glob("*.jsonl")):
        v, r = p.stem.split("__r")
        out[v, int(r)] = [json.loads(l) for l in p.open() if l.strip()]
    return out
def save(name, d): (OUT / name).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
