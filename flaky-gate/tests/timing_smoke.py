"""Short check on the development set: seconds per call, and that the same seed gives the same text (also after a switch of prompt)."""
import json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(HERE))
import run
from engine import Agent, Engine
convs = json.loads((HERE / "data/dev.json").read_text()); agent = Agent(); out = {}
for name, part, T in (("7b", convs, 0.7), ("3b", convs[::4], 0.0)):
    eng = Engine(name); t = time.time()
    rows = run.one_run(eng, agent, f"dev-{name}", T, "base", 1, part, True)
    m = run.ms(rows); print(name, "pass", run.rate(rows), "of", len(rows), "calls", len(m), "mean ms", round(sum(m) / len(m)), "wall s", round(time.time() - t), flush=True)
    out[name] = {"pass": run.rate(rows), "conversations": len(rows), "calls": len(m), "ms_per_call": sum(m) / len(m), "wall_s": sum(r["seconds"] for r in rows)}
    calls = [c for r in rows for c in r["calls"]][:12]
    sys_text = (HERE / "prompts/base.txt").read_text()
    eng.chat((HERE / "prompts/bad-catalog-1.txt").read_text(), calls[0]["user"], 160, T, 1)
    same = sum(eng.chat(sys_text, c["user"], 160, T, c["seed"])["content"] == c["content"] for c in reversed(calls))
    out[name]["same_seed_same_text"] = f"{same}/{len(calls)}"; print(name, "same seed, same text:", same, "of", len(calls), flush=True)
    del eng
agent.close(); (HERE / "data/timing_smoke.json").write_text(json.dumps(out, indent=1) + "\n")
