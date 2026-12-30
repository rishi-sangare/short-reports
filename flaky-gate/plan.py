"""The list of runs in each block, in the order they are run. No model code here, so tests and analysis can import it."""
import hashlib, json, pathlib, random

HERE = pathlib.Path(__file__).parent
ORDER_SEED = 20261230
MANIFEST = json.loads((HERE / "prompts/manifest.json").read_text())
VERSIONS = MANIFEST["versions"]
EDITS = [v for v, m in VERSIONS.items() if m["group"] == "harmless"]
BAD = [v for v, m in VERSIONS.items() if m["group"] == "regression"]
PICK, PICK_BAD = MANIFEST["sampled_edits"], MANIFEST["sampled_regressions"]
REST, REST_BAD = [v for v in EDITS if v not in PICK], [v for v in BAD if v not in PICK_BAD]
BUDGET_MIN = 170  # blocks C and D start only if they fit; A and B always run
CHECK, CHECK_EVERY = {"B": ("base", 2), "C": ("base", 2)}, 4  # this run is a repeat check: it plays every 4th conversation only (25 of 100)

BLOCKS = {  # block -> model, temperature, {version: repeats}
    "A": ("7b", 0.7, {"base": 6, **{v: 2 for v in PICK}, **{v: 1 for v in PICK_BAD}}),   # primary, 34 runs
    "B": ("7b", 0.0, {"base": 2, **{v: 1 for v in PICK + PICK_BAD}}),                    # as shipped, 17 runs and the repeat check
    "C": ("3b", 0.0, {"base": 2, **{v: 1 for v in PICK}}),                               # second model, 13 runs and the repeat check
    "D": ("7b", 0.0, {v: 1 for v in REST + REST_BAD}),                                   # the other edits, 16 runs
}


def runs(block):
    """(version, repeat) pairs in a fixed random order, so base and edited runs are mixed in time."""
    out = [(v, r) for v, n in BLOCKS[block][2].items() for r in range(1, n + 1)]
    random.Random(f"{ORDER_SEED}-{block}").shuffle(out)
    return out


def select(block, version, rep, convs):
    """The conversations that one run plays: all of them, or every 4th in a repeat check."""
    return convs[::CHECK_EVERY] if CHECK.get(block) == (version, rep) else convs


def sha(path): return hashlib.sha256((HERE / path).read_bytes()).hexdigest()


def frozen_files():
    fs = ["PROTOCOL.md", "plan.py", "engine.py", "run.py", "analyze.py", "stats.py", "build_prompts.py", "data/main.json", "data/pilot.json", "data/timing_smoke.json", "run_main.sh"]
    for pat in ("prompts/*", "agent/src/**/*.ts", "agent/evals/*.ts"): fs += [str(p.relative_to(HERE)) for p in HERE.glob(pat) if p.is_file()]
    return sorted(set(fs))
