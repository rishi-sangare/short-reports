"""Step 1 (CPU, before any model run): draw test articles, training blocks and label noise.

Writes design/test.json, design/block_XX.json (row numbers and labels only) and design/summary.json.
"""
import random
from collections import Counter, defaultdict

from common import *


def shingles(t, n=8):
    w = t.split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def add_noise(labels, rng):
    """Give exactly NOISE_RATE of the labels a different class, chosen at random."""
    n = len(labels); flip = set(rng.sample(range(n), int(NOISE_RATE * n)))
    return [rng.choice([l for l in LABELS if l != y]) if i in flip else y for i, y in enumerate(labels)]


def main():
    old = read_json(ROOT / "old/old_article_hashes.json")
    old_all = set(old["train"]) | set(old["valid"]) | set(old["test"])
    assert (len(old["train"]), len(old["valid"]), len(old["test"])) == (2000, 200, 500)
    te_text, te_lab = load_ag_news("test"); tr_text, tr_lab = load_ag_news("train")
    assert len(te_text) == 7600 and len(tr_text) == 120000
    te_h = [text_hash(t) for t in te_text]; tr_h = [text_hash(t) for t in tr_text]
    assert set(old["test"]) <= set(te_h) and set(old["train"]) | set(old["valid"]) <= set(tr_h)
    cte, ctr = Counter(te_h), Counter(tr_h)

    rng = random.Random(DESIGN_SEED)
    test = []
    for lab in LABELS:
        pool = [i for i in range(len(te_text)) if te_lab[i] == lab and cte[te_h[i]] == 1
                and te_h[i] not in ctr and te_h[i] not in old_all]
        test += rng.sample(pool, TEST_PER_CLASS)
    rng.shuffle(test)

    # Training pool: no repeated text, nothing from the first report, no near copy of a test article.
    index = defaultdict(set)
    for i in test:
        for s in shingles(norm(te_text[i])):
            index[s].add(i)
    test_sh = {i: len(shingles(norm(te_text[i]))) for i in test}
    drop = Counter(); pool = defaultdict(list)
    for i in range(len(tr_text)):
        h = tr_h[i]
        if ctr[h] > 1 or h in cte: drop["repeated_text"] += 1; continue
        if h in old_all: drop["in_first_report"] += 1; continue
        sh = shingles(norm(tr_text[i])); hit = Counter(j for s in sh for j in index.get(s, ()))
        if any(k / min(len(sh), test_sh[j]) >= NEAR_DUP for j, k in hit.items()):
            drop["near_copy_of_test"] += 1; continue
        pool[tr_lab[i]].append(i)
    for lab in LABELS:
        rng.shuffle(pool[lab])

    # The spare block sits before blocks 10 to 14, because those were added after the first ten were drawn.
    used, blocks = set(), list(range(N_SPLIT)) + [SMOKE_BLOCK] + list(range(N_SPLIT, N_BLOCKS))
    for k, b in enumerate(blocks):
        rows = [i for lab in LABELS for i in pool[lab][k * PER_CLASS:(k + 1) * PER_CLASS]]
        rng.shuffle(rows)
        truth = [tr_lab[i] for i in rows]
        given = add_noise(truth, random.Random(NOISE_SEED + b))
        assert len(rows) == len(set(rows)) == 4 * PER_CLASS and not used & set(rows)
        assert Counter(truth) == {l: PER_CLASS for l in LABELS}
        assert sum(a != g for a, g in zip(truth, given)) == int(NOISE_RATE * len(rows))
        assert not {tr_h[i] for i in rows} & (old_all | set(te_h))
        used |= set(rows)
        write_json(ROOT / f"design/block_{b:02d}.json",
                   {"block": b, "noise_seed": NOISE_SEED + b, "rows": rows, "truth": truth, "given": given})
    assert len(used) == len(blocks) * 4 * PER_CLASS
    assert Counter(te_lab[i] for i in test) == {l: TEST_PER_CLASS for l in LABELS}
    assert not {te_h[i] for i in test} & old_all
    write_json(ROOT / "design/test.json", {"rows": test, "labels": [te_lab[i] for i in test]})
    s = {"dataset": DATASET, "revision": DATASET_REV, "design_seed": DESIGN_SEED, "dropped": dict(drop),
         "pool": {l: len(pool[l]) for l in LABELS}, "blocks": blocks,
         "sha256": {p.name: sha_file(p) for p in sorted((ROOT / "design").glob("*.json")) if p.name != "summary.json"}}
    write_json(ROOT / "design/summary.json", s); print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
