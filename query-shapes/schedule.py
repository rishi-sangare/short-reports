"""Which training rows each run sees, and in which order. No model code here."""
import json, os, random
from build import DOSES, HERE, OLD, OPS, REPAIR, frames_for, load

BATCH = 8
# 28 runs: the primary dose (40) gets 8 seeds per arm, the rest is the dose curve
PRIMARY_SEEDS, CURVE_SEEDS, ZERO_SEEDS = range(8), range(2), range(4)


def runs():
    """In run order. Seed 0 with no repair is the gate run. The two primary arms alternate."""
    out = [{"arm": "zero", "dose": 0, "seed": 0}]
    for s in PRIMARY_SEEDS:
        out += [{"arm": a, "dose": 40, "seed": s} for a in (("one", "spread") if s % 2 else ("spread", "one"))]
    out += [{"arm": "zero", "dose": 0, "seed": s} for s in ZERO_SEEDS if s]
    out += [{"arm": a, "dose": d, "seed": s} for d in (160, 12) for s in CURVE_SEEDS for a in ("spread", "one")]
    for r in out:
        r["name"] = f"{r['arm']}-d{r['dose']}-s{r['seed']}"
    return out


def pools(data=""):
    rows, p = load(f"{HERE}/data/train_pool{data}.jsonl"), {}
    for r in rows:
        p.setdefault(r["frame"], []).append(r)
    for f in sorted(p):
        random.Random("pool " + f).shuffle(p[f])
    return p


def spread_order(pool, seed):
    """Own block of 10 first, then a block of 30 (only used at dose 160, seeds 0 and 1)."""
    own = pool[10 * seed: 10 * seed + 10]
    b = 20 + 30 * (seed % 2)
    return own + pool[b: b + 30]


def repair_rows(p, arm, dose, seed, op):
    if arm == "zero":
        return []
    if arm == "one":
        f = frames_for(op, seed)
        k = 0 if seed < 4 else 40
        rows = p[f][k: k + dose] if dose <= 40 else p[f][:dose]
    else:
        per = [spread_order(p[f], seed)[: dose // 4] for f in REPAIR[op]]
        rows = [x for group in zip(*per) for x in group]
    assert len(rows) == dose and len({r["id"] for r in rows}) == dose, (arm, dose, seed, op, len(rows))
    return rows


def stream(p, run, steps):
    """Exactly steps*8 rows. The table is base rows then repair rows by operator.
    The order depends only on (dose, seed), so the two arms get the same base
    rows in the same places and differ only in what fills the repair slots."""
    table = [r for f in OLD for r in p[f]]
    for op in OPS:
        table += repair_rows(p, run["arm"], run["dose"], run["seed"], op)
    rng, order = random.Random(f"order {run['dose']} {run['seed']}"), []
    while len(order) < steps * BATCH:
        o = list(range(len(table)))
        rng.shuffle(o)
        order += o
    return [table[i] for i in order[: steps * BATCH]]
