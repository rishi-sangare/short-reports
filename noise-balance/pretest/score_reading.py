"""Scores the blind reading of 80 articles from set C of spare block 90. Reads reading_block_90.json, no article text."""
import json
from collections import Counter
from pathlib import Path
R = json.loads((Path(__file__).parent / "reading_block_90.json").read_text())["items"]
def group(r):
    return "dataset mistake" if r["dataset"] not in (r["best"], r["second"]) else "mixed" if r["second"] else "clearly the dataset's class"
for miss in (True, False):
    x = [r for r in R if (r["judge"] != r["dataset"]) == miss]
    print("judge does not return the label" if miss else "judge returns the label", len(x), dict(Counter(map(group, x))))
    for l in sorted({r["dataset"] for r in x}):
        print("   ", l, dict(Counter(group(r) for r in x if r["dataset"] == l)))
    if miss:
        print("    best class: dataset's", sum(r["best"] == r["dataset"] for r in x), ", judge's", sum(r["best"] == r["judge"] for r in x), ", unreadable judge answers", sum(r["judge"] is None for r in x))
        print("    dataset mistakes:", [(r["row"], r["dataset"], r["best"], r["judge"]) for r in x if group(r) == "dataset mistake"])
