"""Prints saved conversations for reading by eye. Usage: r6_read.py block version rep conv [conv ...]"""
from common import *
b, v, r, *ids = sys.argv[1:]
R = {x["conv"]: x for x in load(b)[v, int(r)]}; B0 = {x["conv"]: x for x in load(b)["base", 1]}; Cn = {c["id"]: c for c in MAIN}
for i in ids:
    x, y, c = R[i], B0[i], Cn[i]
    print(f"\n### {b} {v} r{r} {i} pass={x['result']['pass']} want={json.dumps(c['expect'])}"); print("  failed:", [k.get("detail") for k in x["result"]["checks"] if not k["pass"]])
    for n, t in enumerate(x["result"]["turns"]):
        u = y["result"]["turns"][n] if n < len(y["result"]["turns"]) else {}
        print(f"  U{n+1}{' [yes]' if c['turns'][n].get('yes') else ''}{' [optout]' if c['turns'][n].get('optOut') else ''}: {t['say']}\n     raw : {t['raw']}" + (f"  PARSE:{t['parseError'][:60]}" if t["parseError"] else "") + (f"\n     base: {u.get('raw')}" if u.get("raw") != t["raw"] else "") + f"\n     -> {t['kind']}: {' || '.join(t['replies'])[:230]}")
        if t["grounding"]: print("     grounding:", json.dumps(t["grounding"])[:200])
