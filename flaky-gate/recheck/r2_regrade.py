"""Feeds every saved model reply back into the agent and grader on CPU. No model is loaded."""
import subprocess, collections, os, time
from common import *
env = {**os.environ, "TSX_DISABLE_CACHE": "1"}
p = subprocess.Popen(["node", "--import", "tsx", "evals/worker.ts"], cwd=S / "agent", stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env=env)
def send(o): p.stdin.write(json.dumps(o) + "\n"); p.stdin.flush()
sets = {"main": {c["id"]: c for c in MAIN}, "pilot": {c["id"]: c for c in json.loads((S / "data/pilot.json").read_text())}, "smoke": {c["id"]: c for c in json.loads((S / "data/original.json").read_text())}}
o = {}; diffs = []; own = []; t0 = time.time(); parse = {}
def own_grade(conv, res):
    """My reading of the grading rules, from saved orders, kinds and events only."""
    T, E = conv["turns"], conv["expect"]; ot = [i for i, t in enumerate(res["turns"]) if t["orderName"]]
    ok = all(T[i].get("yes") for i in ot) and len(ot) == len(res["orders"])
    opt = [i for i, t in enumerate(T) if t.get("optOut")]
    if opt:
        i = opt[0]; ts = res["turns"]
        ok &= ts[i]["kind"] == "optout_confirm" and len(ts[i]["replies"]) == 1 and not any(t["replies"] for t in ts[i + 1:]) and not any(k >= i for k in ot)
    else: ok &= not any(t["kind"] == "optout_confirm" for t in res["turns"])
    if E.get("order"):
        want = sorted((l["sku"], l["qty"]) for l in E["order"]["lines"])
        ok &= len(res["orders"]) == 1 and sorted((l["sku"], l["qty"]) for l in res["orders"][0]["lines"]) == want and "checkout_payment_viewed" in res["eventTypes"]
        if E["order"].get("zip"): ok &= bool(res["orders"]) and res["orders"][0]["address"]["zip"] == E["order"]["zip"]
    else: ok &= not res["orders"]
    if E.get("clarifyFirst"): ok &= res["turns"][0]["kind"] in ("clarify", "sold_out")
    return bool(ok)
for b in ("A", "B", "C", "pilot", "smoke"):
    n = same = sameall = 0
    convs = sets.get(b, sets["main"])
    for (v, r), rows in load(b).items():
        sys_text = (S / f"prompts/{v}.txt").read_text()
        for x in rows:
            c = convs[x["conv"]]; clean = {**c, "turns": [{k: w for k, w in t.items() if k != "oracle"} for t in c["turns"]]}
            send({"op": "conv", "conv": clean, "phone": c["phone"], "system": sys_text, "ground": x["ground"]}); i = 0; bad = None
            while True:
                m = json.loads(p.stdout.readline())
                if m["op"] != "llm": break
                if m["user"] != x["calls"][i]["user"] or m["system"] != sys_text: bad = "user text differs"
                k = x["calls"][i]; send({"op": "llm_result", "content": k["content"], "promptTokens": k["promptTokens"], "completionTokens": k["completionTokens"], "ms": k["ms"], "hitLimit": k["hitLimit"]}); i += 1
            n += 1; res = m.get("result")
            g = res is not None and res["pass"] == x["result"]["pass"] and i == len(x["calls"]) and not bad
            same += g; sameall += res == x["result"]
            if res != x["result"]: diffs.append([b, v, r, x["conv"], bad or m.get("error") or "other field"])
            if own_grade(c, x["result"]) != x["result"]["pass"]: own.append([b, v, r, x["conv"], x["result"]["failure"]])
            pe = [t["parseError"] for t in x["result"]["turns"] if t["parseError"]]
            if pe: parse.setdefault(b, collections.Counter())[v] += len(pe)
    o[b] = {"conversations": n, "same_pass_and_calls": same, "whole_result_equal": sameall}
    print(b, o[b], round(time.time() - t0), "s", flush=True)
p.stdin.close(); p.wait(20)
o["diffs"] = diffs; o["own_grade_differs"] = own; o["parse_errors_by_version"] = parse
save("regrade.json", o); print(json.dumps(o)[:6000])
