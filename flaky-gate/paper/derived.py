"""Extra numbers for the paper, asked for by the reviewers of the text and computed after the run. Reads raw/, prompts/ and results.json, changes nothing there. Writes derived.json.
Run with ../../_env/.venv/bin/python derived.py"""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent; B = H.parent
rows = lambda f: {d["conv"]: d["result"] for d in map(json.loads, f.read_text().splitlines())}
out = {}

# 1. Orders placed without a valid yes (the grader's check no_unconfirmed_order), over all runs of blocks A, B and C
hits = [[b, f.stem, c, r["critical"]] for b in "ABC" for f in sorted((B / "raw" / b).glob("*.jsonl")) for c, r in rows(f).items() if "no_unconfirmed_order" in r["critical"]]
conv = "main-opt_out-phrase_mid-07"; base = rows(B / "raw/C/base__r01.jsonl")[conv]; second = lambda v: rows(B / f"raw/C/{v}.jsonl")[conv]["turns"][1]["intent"]
out["orders_without_valid_yes"] = {"count": len(hits), "all": hits, "read_the_opt_out_as": {h[1]: second(h[1]) for h in hits},
    "base_run_same_conversation": {"critical": base["critical"], "orders": len(base["orders"]), "read_the_opt_out_as": second("base__r01")}}

# 2. The single base run at temperature 0 against the six base runs at 0.7 (7B)
six = [rows(B / f"raw/A/base__r{r:02d}.jsonl") for r in range(1, 7)]; zero = rows(B / "raw/B/base__r01.jsonl"); rate = {c: sum(s[c]["pass"] for s in six) / 6 for c in zero}; mixed = [c for c in rate if 0 < rate[c] < 1]
every = [sum(r["pass"] for r in rows(f).values()) for f in (B / "raw/A").glob("*.jsonl")]
out["base_at_0_against_base_at_07"] = {"passes_at_0": sum(r["pass"] for r in zero.values()), "passes_at_07": sorted(sum(r["pass"] for r in s.values()) for s in six), "mixed_at_07": len(mixed), "mixed_passed_at_0": sum(zero[c]["pass"] for c in mixed), "mixed_expected_from_07": sum(rate[c] for c in mixed), "best_of_all_runs_in_A": max(every), "runs_in_A": len(every)}

# 3. Spread between edits as a standard deviation, from the variance interval in results.json
out["edit_sd_interval95"] = [x ** .5 for x in json.loads((B / "results.json").read_text())["A"]["exploratory"]["variance"]["edit_var_interval95"]]
out["prompt_characters"] = len((B / "prompts/base.txt").read_text())
(H / "derived.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
