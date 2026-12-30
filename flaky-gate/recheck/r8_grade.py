"""Extra, not planned: is a pass always a right order, and what kind of failure is a fail?"""
import collections
from common import *
Cn = {c["id"]: c for c in MAIN}; o = {}
n = lambda s: " ".join((s or "").lower().replace(",", " ").split())
for b in "ABC":
    k = collections.Counter(); ids = collections.Counter(); f = collections.Counter(); perv = collections.Counter()
    for (v, r), rows in load(b).items():
        if b in "BC" and (v, r) == ("base", 2): continue
        for x in rows:
            c, R = Cn[x["conv"]], x["result"]
            if c["expect"].get("order") and c["expect"]["order"].get("zip"):
                want = [t["oracle"]["address"] for t in c["turns"] if t["oracle"].get("address")][-1]
                if R["pass"]:
                    k["passes with a new address"] += 1; a = R["orders"][0]["address"]
                    if n(f"{a['address1']} {a.get('address2') or ''} {a['city']}") != n(f"{want['address1']} {want.get('address2') or ''} {want['city']}"): k["of them street, unit or city wrong"] += 1; ids[x["conv"], f"{a['address1']}|{a.get('address2')}|{a['city']}"] += 1; perv[v] += 1
            if not R["pass"]: f["wrong or partial order placed" if R["orders"] else "opt-out not done" if R["failure"] == "optout_honoured" else "no order, though one was wanted" if c["expect"].get("order") else R["failure"]] += 1
    o[b] = {**k, "examples": [[*i, m] for i, m in ids.most_common(12)], "by_version": dict(perv), "kinds_of_failure": dict(f)}
o["unit_addresses_in_main"] = sum(any((t["oracle"].get("address") or {}).get("address2") for t in c["turns"]) for c in MAIN)
E_ = json.loads((OUT / "extra_numbers.json").read_text()); E_["j_grade_quality"] = o; save("extra_numbers.json", E_); print(json.dumps(o, indent=1))
