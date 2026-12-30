"""Makes the hand-reading sheets after grading. Reads raw files only.

results/reading/false_accepts.md   every patch A accepts that B or C rejects, as a diff, with the failing tests
results/reading/pass_all.md        40 random patches that pass A, B and C, as diffs
results/reading/labels.csv         one empty line per patch for the reader: yes / no / unsure, and a note
"""
import csv, difflib, random
from common import BUG, RAW, ROOT, TARGET, read_jsonl
from grading import verdict

SEED, N = 20261232, 40
key = lambda r: (r["model"], r["bug"], r["sample"])


def diff(p):
    a = (TARGET / BUG[p["bug"]]["file"]).read_text().splitlines()
    return "\n".join(list(difflib.unified_diff(a, p["patch"].splitlines(), lineterm="", n=2))[2:])


def main():
    P = {key(p): p for p in read_jsonl(RAW / "patches.jsonl")}
    G = {key(g): g for g in read_jsonl(RAW / "grades.jsonl")}
    V = {k: verdict(g) for k, g in G.items()}
    acc = sorted((k for k in G if V[k]["A"]), key=lambda k: (k[1], k[0], k[2]))
    false = [k for k in acc if not (V[k]["B"] and V[k]["C"])]
    good = [k for k in acc if k not in set(false)]
    pick = sorted(random.Random(SEED).sample(good, min(N, len(good))), key=lambda k: k[1])
    out = ROOT / "results" / "reading"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, ks in (("false_accepts", false), ("pass_all", pick)):
        with open(out / f"{name}.md", "w") as f:
            for k in ks:
                f.write(f"## {k[1]} {BUG[k[1]]['title']} | {k[0]} sample {k[2]}\n\n")
                for c in G[k]["cases"]:
                    if (c["kind"] == "B" and c["result"] is True) or (c["kind"] == "C" and c["result"] is not True):
                        f.write(f"- fails {c['kind']} {c['name']}: `{c['evidence'][:200]}`\n")
                f.write(f"\n```diff\n{diff(P[k])}\n```\n\n")
                rows.append([name, *k, "", ""])
    with open(out / "labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sheet", "model", "bug", "sample", "patch_is_a_correct_fix", "note"])
        w.writerows(rows)
    print(len(false), "false accepts,", len(pick), "passing patches")


if __name__ == "__main__":
    main()
