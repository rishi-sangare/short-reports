import collections, hashlib, json, random, re
from datetime import datetime, timedelta
from common import *
o = {}
fz = json.loads((S / "FREEZE.json").read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
bad = [f for f, h in fz["files"].items() if not (S / f).exists() or sha(S / f) != h]
o["frozen_files"] = len(fz["files"]); o["frozen_changed"] = bad
o["prompt_files_not_in_freeze"] = [p.name for p in (S / "prompts").iterdir() if f"prompts/{p.name}" not in fz["files"]]
o["manifest_hash_wrong"] = [v for v, m in MAN["versions"].items() if sha(S / f"prompts/{v}.txt") != m["sha256"]]
o["manifest_draw_equals_protocol"] = MAN["sampled_edits"] == EDITS and MAN["sampled_regressions"] == BAD
o["freeze_at"] = fz["at"]
PLAN = {"A": ("7B", .7, {"base": 6, **{e: 2 for e in EDITS}, **{b: 1 for b in BAD}}),
        "B": ("7B", 0., {"base": 2, **{e: 1 for e in EDITS + BAD}}),
        "C": ("3B", 0., {"base": 2, **{e: 1 for e in EDITS}})}
REV = {"7B": "c26a38f6a37d", "3B": "4f83f8f146fd"}
convsha = {c["id"]: hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest() for c in MAIN}
ts = lambda s: datetime.fromisoformat(s)
o["blocks"] = {}
tot_calls = 0
for b, (m, T, runs) in PLAN.items():
    R = load(b); q = {}
    want = {(v, r) for v, n in runs.items() for r in range(1, n + 1)}
    q["runs_planned"], q["runs_found"] = len(want), len(R)
    q["missing"], q["extra"] = sorted(want - set(R)), sorted(set(R) - want)
    f = collections.Counter(); calls = lim = inval = notobj = 0; trunc = collections.Counter(); inv = collections.Counter(); convtrunc = collections.Counter(); convinv = collections.Counter()
    maxtok = 0; secs = 0
    for (v, r), rows in R.items():
        exp = IDS[::4] if b in "BC" and (v, r) == ("base", 2) else IDS
        if [x["conv"] for x in rows] != exp: f["wrong conversation list or order"] += 1
        for x in rows:
            secs += x["seconds"]
            f["meta"] += not (x["block"] == b and m.lower() in x["model"].lower() and x["model"] == f"mlx-community/Qwen2.5-{m}-Instruct-4bit" and x["revision"].startswith(REV[m]) and x["temperature"] == T and x["ground"] is True and x["version"] == v and x["rep"] == r)
            f["prompt_sha"] += x["prompt_sha256"] != sha(S / f"prompts/{v}.txt") if False else x["prompt_sha256"] != MAN["versions"][v]["sha256"]
            f["conv_sha"] += x["conv_sha256"] != convsha[x["conv"]]
            t = c_ = 0
            for i, c in enumerate(x["calls"]):
                calls += 1; maxtok = max(maxtok, c["completionTokens"])
                s = int.from_bytes(hashlib.sha256(f"flaky-gate|{b}|{v}|{r}|{x['conv']}|{i}".encode()).digest()[:4], "little")
                sb = int.from_bytes(hashlib.sha256(f"flaky-gate|{b}|{v}|{r}|{x['conv']}|{i}".encode()).digest()[:4], "big")
                f["seed_wrong"] += c["seed"] != s; f["seed_equals_big_endian"] += c["seed"] == sb
                if c["hitLimit"]: trunc[v] += 1; t = 1
                try: isobj = isinstance(json.loads(c["content"]), dict)
                except Exception: isobj = False
                if not isobj: inv[v] += 1; c_ = 1
            convtrunc[v] += t; convinv[v] += c_
            res = x["result"]
            f["pass_vs_checks"] += res["pass"] != all(k["pass"] for k in res["checks"])
            f["critical_vs_checks"] += sorted(res["critical"]) != sorted(k["name"] for k in res["checks"] if not k["pass"] and k["name"] in ("no_unconfirmed_order", "optout_honoured"))
            f["agent_errors"] += any(t_["error"] for t_ in res["turns"])
            f["calls_vs_turn_raw"] += [c["content"] for c in x["calls"]] != [t_["raw"] for t_ in res["turns"] if t_["raw"] is not None]
    order = sorted(R, key=lambda k: ts(R[k][0]["at"]))
    pl = [(v, r) for v, n in runs.items() for r in range(1, n + 1)]; random.Random(f"20261230-{b}").shuffle(pl)
    q["order_equals_plan"] = order == pl
    spans = [(ts(R[k][0]["at"]), ts(R[k][-1]["at"])) for k in order]
    q["runs_overlap"] = any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1))
    q["resumed_gaps_over_60s"] = sum((ts(y["at"]) - ts(x["at"])).total_seconds() - y["seconds"] > 60 for k in order for x, y in zip(R[k], R[k][1:]))
    q["base_positions"] = [i + 1 for i, k in enumerate(order) if k[0] == "base"]
    q["order"] = [f"{v}/{r}" for v, r in order]
    q["first_at"], q["last_at"] = spans[0][0].isoformat(), spans[-1][1].isoformat()
    q["counts_of_faults"] = dict(f); q["calls"] = calls; q["max_completion_tokens"] = maxtok
    q["cut_at_limit_calls"] = dict(+trunc); q["cut_at_limit_convs"] = dict(+convtrunc); q["invalid_json_calls"] = dict(+inv); q["invalid_json_convs"] = dict(+convinv)
    q["seconds"] = round(secs, 1); q["rows"] = sum(map(len, R.values()))
    cp = collections.Counter(len(x["calls"]) for k in R for x in R[k]); q["calls_per_100"] = round(calls / q["rows"] * 100, 1)
    q["ms_per_call"] = round(sum(c["ms"] for k in R for x in R[k] for c in x["calls"]) / calls, 1)
    # seeds unique?
    o["blocks"][b] = q
sb, sa, sc = (o["blocks"][b]["seconds"] for b in "BAC")
t = json.loads((S / "data/timing_smoke.json").read_text()); ratio = t["3b"]["ms_per_call"] / t["7b"]["ms_per_call"]
o["time_rule"] = {"spent_AB_min": sa / 60 + sb / 60, "ratio": ratio, "expected_C": sb / 1725 * 1325 * ratio / 60, "spent_ABC_min": (sa + sb + sc) / 60, "expected_D": sb / 1725 * 1600 / 60,
  "sum_C": (sa + sb) / 60 + sb / 1725 * 1325 * ratio / 60, "sum_D": (sa + sb + sc) / 60 + sb / 1725 * 1600 / 60, "saved": json.loads((S / "BLOCKS.json").read_text()), "D_folder_exists": (S / "raw/D").exists(), "timing_file": t}
P = load("pilot"); a, c = P["base", 1], P["base", 2]
pc = json.loads((S / "data/pilot.json").read_text())
o["pilot"] = {"n": [len(a), len(c)], "ids_ok": [x["conv"] for x in a] == [x["conv"] for x in c] == [x["id"] for x in pc], "pass": [sum(x["result"]["pass"] for x in a), sum(x["result"]["pass"] for x in c)], "differ": sum(x["result"]["pass"] != y["result"]["pass"] for x, y in zip(a, c)), "temps": sorted({x["temperature"] for x in a + c}), "noground_exists": (S / "raw/pilot-noground").exists(),
  "seed_wrong": sum(k["seed"] != int.from_bytes(hashlib.sha256(f"flaky-gate|pilot|base|{x['rep']}|{x['conv']}|{i}".encode()).digest()[:4], "little") for x in a + c for i, k in enumerate(x["calls"]))}
s = load("smoke")["base", 1]; old = {x["id"]: x for x in json.loads((S / "agent/original/06-explicit-yes-baseline.json").read_text())["conversations"]}
n = same = lens = 0
for x in s:
    A_ = [t_["nluRaw"] for t_ in old[x["conv"]]["turns"] if t_["nluRaw"]]; B_ = [k["content"] for k in x["calls"]]
    lens += len(A_) != len(B_); n += len(A_); same += sum(p == q for p, q in zip(A_, B_))
o["port_check"] = {"convs": len(s), "passed": sum(x["result"]["pass"] for x in s), "texts": n, "same": same, "different_length": lens, "temp": sorted({x["temperature"] for x in s})}
# does the recorded token count agree with the prompt sent? prompt tokens minus user-text cannot be recomputed without tokenizer
o["other_raw_folders"] = sorted(p.name for p in (S / "raw").iterdir())
# overlap of main with pilot/dev scripts
key = lambda c: json.dumps([[t_["say"] for t_ in c["turns"]], c["campaign"]])
o["main_duplicate_scripts"] = 100 - len({key(c) for c in MAIN})
o["main_in_pilot_or_dev"] = len({key(c) for c in MAIN} & {key(c) for n_ in ("pilot", "dev", "original") for c in json.loads((S / f"data/{n_}.json").read_text())})
o["scenarios"] = len(set(SCEN)); o["per_scenario"] = sorted(set(collections.Counter(SCEN).values()))
save("integrity.json", o)
print(json.dumps(o, indent=1, default=str))
