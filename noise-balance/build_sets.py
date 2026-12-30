"""Step 3 (CPU, after the judge): build the four training sets of every block, with checks.

  F  what the filter keeps: judge answer == given (noisy) label
  B  F with each wrong-label example swapped for a correctly labelled article of the class it was
     labelled as, one for which the judge returns the label and which the noise had removed from F
  C  clean articles, class counts equal to B, random inside each true class. Built from B in place:
     same class at every position, and only the articles the judge does not label correctly are new
  D  clean articles, equal class counts, drawn at random, same total size
"""
import random, sys
from collections import Counter

from common import *


def make_sets(rows, truth, given, judge, seed):
    """Lists of (position in the block, label). Pure function, so it can be tested."""
    n = len(rows); rng = random.Random(seed)
    F = [(i, given[i]) for i in range(n) if judge[i] == given[i]]
    rng.shuffle(F)
    in_F = {i for i, _ in F}
    spare = {l: [i for i in range(n) if truth[i] == judge[i] == l and i not in in_F] for l in LABELS}
    for l in LABELS: rng.shuffle(spare[l])
    need = Counter(l for i, l in F if truth[i] != l)
    for l in LABELS:
        assert len(spare[l]) >= need[l], f"not enough spare {l} articles"
    B = [(i, l) if truth[i] == l else (spare[l].pop(), l) for i, l in F]
    cnt = Counter(l for _, l in F)
    by = {l: [i for i in range(n) if truth[i] == l] for l in LABELS}
    # C: draw a plain random sample of the class, keep only its articles that the judge does not label
    # correctly, and put them in random places of that class in B. The articles of B that stay are a random
    # subset of the judge-correct ones, so C is still a plain random sample of the class.
    C = B[:]
    for l in LABELS:
        new = [i for i in rng.sample(by[l], cnt[l]) if judge[i] != l]
        for p, i in zip(rng.sample([p for p, x in enumerate(B) if x[1] == l], len(new)), new): C[p] = (i, l)
    q, r = divmod(len(F), 4); order = LABELS[:]; rng.shuffle(order)
    D = [(i, l) for k, l in enumerate(order) for i in rng.sample(by[l], q + (k < r))]
    rng.shuffle(D)
    return {"F": F, "B": B, "C": C, "D": D}


def check(sets, truth, given, judge):
    F, B, C, D = (sets[k] for k in "FBCD")
    c = {k: Counter(l for _, l in v) for k, v in sets.items()}
    wrong = {k: sum(truth[i] != l for i, l in v) for k, v in sets.items()}
    assert len(F) == len(B) == len(C) == len(D)
    assert [l for _, l in F] == [l for _, l in B] == [l for _, l in C], "labels differ by position"
    assert max(c["D"].values()) - min(c["D"].values()) <= 1
    assert wrong["B"] == wrong["C"] == wrong["D"] == 0 < wrong["F"]
    for k, v in sets.items(): assert len({i for i, _ in v}) == len(v), f"repeat in {k}"
    assert all(judge[i] == given[i] == l for i, l in F)
    assert all(judge[i] == truth[i] == l for i, l in B)
    assert sum(a != b for a, b in zip(F, B)) == wrong["F"]
    # B and C differ exactly where C holds an article that the judge does not label correctly
    assert all((a != b) == (judge[b[0]] != b[1]) for a, b in zip(B, C))
    assert min(c["F"].values()) >= 30, "a class nearly vanished"


def load_judge(b, root=ROOT):
    d = read_json(root / f"design/block_{b:02d}.json")
    ans = {r["row"]: r["raw"] for p in sorted((root / f"judge/block_{b:02d}").glob("part_*.jsonl")) for r in read_jsonl(p)}
    assert set(ans) == set(d["rows"]), f"judge answers incomplete for block {b}"
    return d, [parse(ans[i])[0] for i in d["rows"]]


def build(b, root=ROOT):
    """Write the sets of one block and return the share of C for which the judge does not return the label."""
    d, judge = load_judge(b, root); T, G = d["truth"], d["given"]
    sets = make_sets(d["rows"], T, G, judge, SET_SEED + b); check(sets, T, G, judge)
    out = {"block": b, "set_seed": SET_SEED + b}
    for k, v in sets.items(): out[k] = [[d["rows"][i], l] for i, l in v]
    write_json(root / f"sets/block_{b:02d}.json", out)
    c = Counter(l for _, l in sets["F"]); miss = [judge[i] for i, l in sets["C"] if judge[i] != l]
    print(f"block {b}: kept {len(sets['F'])}, classes {'/'.join(str(c[l]) for l in LABELS)}, "
          f"wrong labels {sum(T[i] != l for i, l in sets['F'])}, in C the judge does not return the label for "
          f"{len(miss) / len(sets['C']):.1%} (another class {sum(x is not None for x in miss)}, unreadable {miss.count(None)})", flush=True)
    return len(miss) / len(sets["C"])


if __name__ == "__main__":
    share = [build(b) for b in range(N_BLOCKS)]; m = sum(share) / len(share)
    write_json(ROOT / "gates/g4.json", {"not_returned_share_C": share, "mean": m, "pass_mark": G4_MIN, "pass": m >= G4_MIN})
    print(f"gate G4: the judge does not return the label for {m:.1%} of the articles in C, {'PASS' if m >= G4_MIN else 'FAIL'}")
    sys.exit(m < G4_MIN)
