"""Extra, not planned: (1) what the unreadable replies look like and what happens if one stray closing brace is dropped; (2) how often the code guard stops a wrong 'confirm';
(3) prompt length in tokens against the recorded count, on CPU; (4) the agent error in block A; (5) always failing conversations."""
import collections, os, subprocess, glob
from common import *
o = {}; Cn = {c["id"]: c for c in MAIN}
def obj(s):
    a, b = s.find("{"), s.rfind("}")
    try: json.loads(s[a:b + 1]); return True
    except Exception: return False
kinds = collections.Counter(); ex = {}
for b in "AC":
    for (v, r), rows in load(b).items():
        for x in rows:
            for c in x["calls"]:
                s = c["content"]
                if not obj(s):
                    k = "readable after one trailing } is dropped" if s.rstrip().endswith("}") and obj(s.rstrip()[:-1]) else "other"; kinds[b, k] += 1; ex.setdefault(f"{b} {k}", []).append([v, r, x["conv"], s[-110:]])
o["unreadable_kinds"] = {f"{b}: {k}": n for (b, k), n in kinds.items()}; o["unreadable_examples"] = {k: v[:3] if "readable" in k else v for k, v in ex.items()}
p = subprocess.Popen(["node", "--import", "tsx", "evals/worker.ts"], cwd=S / "agent", stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env={**os.environ, "TSX_DISABLE_CACHE": "1"})
def send(z): p.stdin.write(json.dumps(z) + "\n"); p.stdin.flush()
base = {x["conv"]: x["result"]["pass"] for x in load("C")["base", 1]}; fix = {}
for (v, r), rows in load("C").items():
    if (v, r) == ("base", 2): continue
    st = collections.Counter(); T = (S / f"prompts/{v}.txt").read_text(); new = {}
    for x in rows:
        new[x["conv"]] = x["result"]["pass"]
        if all(obj(c["content"]) for c in x["calls"]): continue
        c = Cn[x["conv"]]; send({"op": "conv", "conv": {**c, "turns": [{k: w for k, w in t.items() if k != "oracle"} for t in c["turns"]]}, "phone": c["phone"], "system": T, "ground": True}); i = 0; left = False
        while True:
            m = json.loads(p.stdout.readline())
            if m["op"] != "llm": break
            if i < len(x["calls"]) and m["user"] == x["calls"][i]["user"] and not left:
                s = x["calls"][i]["content"]; s = s if obj(s) else s.rstrip()[:-1]
            else: left = True; s = '{"intent":"other","items":[],"address":null}'   # the saved run has no reply for this new situation
            send({"op": "llm_result", "content": s, "promptTokens": 0, "completionTokens": 0, "ms": 0, "hitLimit": False}); i += 1
        if left: st["cannot be replayed (a later prompt would change)"] += 1; new[x["conv"]] = None
        else: st["passes after the repair" if m["result"]["pass"] else "still fails"] += 1; new[x["conv"]] = m["result"]["pass"]
    fix[v] = {**st, "score_as_run": sum(x["result"]["pass"] for x in rows), "score_at_least_after_repair": sum(bool(z) for z in new.values()), "unknown": sum(z is None for z in new.values())}
o["stray_brace_repair_3B"] = fix; p.stdin.close(); p.wait(20)
g = {}
for b in "AB":
    for (v, r), rows in load(b).items():
        if (b, v, r) == ("B", "base", 2): continue
        g[f"{b} {v} r{r}"] = [sum(bool(t["guard"]) for x in rows for t in x["result"]["turns"]), sum(t["intent"] == "confirm" and not Cn[x["conv"]]["turns"][i].get("yes") for x in rows for i, t in enumerate(x["result"]["turns"]))]
o["guard_fired_and_model_confirm_on_non_yes_turns"] = g
o["guard_text"] = collections.Counter(json.dumps(t["guard"])[:80] for x in load("B")["bad-rule-1", 1] for t in x["result"]["turns"] if t["guard"])
o["grounding_changes_per_run_B"] = {v: sum(len(t["grounding"] or []) for x in rows for t in x["result"]["turns"]) for (v, r), rows in load("B").items() if r == 1}
o["agent_errors"] = [[v, r, x["conv"], x["result"]["pass"], [t["error"] for t in x["result"]["turns"] if t["error"]]] for (v, r), rows in load("A").items() for x in rows if any(t["error"] for t in x["result"]["turns"])]
A = load("A"); cnt = collections.Counter(x["conv"] for (v, r), rows in A.items() if v not in BAD for x in rows if not x["result"]["pass"]); o["failed_in_all_30_runs_A"] = [k for k, n in cnt.items() if n == 30]
o["failed_checks_A_30_runs"] = collections.Counter(x["result"]["failure"] for (v, r), rows in A.items() if v not in BAD for x in rows if not x["result"]["pass"])
# prompt tokens, CPU tokenizer only
try:
    os.environ["HF_HUB_OFFLINE"] = "1"
    from transformers import AutoTokenizer
    t = {}
    for m in ("7B", "3B"):
        d = glob.glob(os.path.expanduser(f"~/.cache/huggingface/hub/models--mlx-community--Qwen2.5-{m}-Instruct-4bit/snapshots/*"))
        tok = AutoTokenizer.from_pretrained([q for q in d if os.path.basename(q).startswith({"7B": "c26a", "3B": "4f83"}[m])][0])
        n = bad = 0; lens = {}
        for b in ("AB" if m == "7B" else "C"):
            for (v, r), rows in load(b).items():
                T = (S / f"prompts/{v}.txt").read_text()
                for x in rows[::10]:
                    c = x["calls"][0] if x["calls"] else None
                    if not c: continue
                    k = len(tok.apply_chat_template([{"role": "system", "content": T}, {"role": "user", "content": c["user"]}], add_generation_prompt=True, tokenize=True, return_dict=False)); n += 1; bad += k != c["promptTokens"]
                lens[v] = len(tok(T)["input_ids"])
        t[m] = {"calls_checked": n, "wrong_length": bad, "prompt_tokens_by_version": lens}
    o["prompt_length_check"] = t
except Exception as e: o["prompt_length_check"] = repr(e)
E_ = json.loads((OUT / "extra_numbers.json").read_text()); E_["i_replies_guards_prompt_length"] = o; save("extra_numbers.json", json.loads(json.dumps(E_, default=str)))
print(json.dumps(o, indent=1, default=str))
