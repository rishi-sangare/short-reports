"""Build the frozen split and every training file. No model, no network.

    python code/build_data.py

Reads data/source/old_split.jsonl (the pilot's 2,620 described queries).
Writes data/items.jsonl, data/test.jsonl, data/valid.jsonl, data/train/<fold>/,
data/shots.json, data/big_requests.json, data/kinds.json and data/manifest.json.
Running it twice gives byte-identical files.
"""
import json
import os
import re
from collections import Counter, defaultdict

from common import (BIG_FAMILIAR_Q, DATA, FOLDS, KINDS, N_TEST_Q, N_VALID_Q, PILOT_KIND, SYSTEM, h, read_jsonl,
                    sha256, write_json, write_jsonl)

OLD_HELD_OUT_REPOS = {"etcd", "vitest"}
LITERAL = ("symbol", "repo", "identifier", "identifier_a", "identifier_b", "method", "receiver_type",
           "directory", "file_name", "error_message")


def missing(e, nl):
    """Facts the gold query needs that this request never states. Such a request cannot be
    turned into the gold query by any model, so it is dropped from every split."""
    low, out = nl.lower(), []
    for k in LITERAL:
        v = e["facts"].get(k)
        if v and v.rstrip("/").lower() not in low:
            out.append(k)
    q = e["query"]
    if "-file:_test" in q and "test" not in low.replace(e["facts"].get("error_message", "\0").lower(), " "):
        out.append("exclude tests")
    if "case:yes" in q and not re.search(r"\b(exact\w*|case)\b", low):
        out.append("case")
    if "lang:" in q:
        lang = q.split("lang:")[1].split()[0]
        if not re.search(r"\b" + lang + r"\b", low):
            out.append("lang")
    return out


def features(q):
    """Syntax pieces of a query, used only to describe how new a hidden kind is."""
    f = set()
    if re.search(r"(^| )repo:", q): f.add("repo:")
    if re.search(r"(^| )sym:", q): f.add("sym:")
    if "lang:" in q: f.add("lang:")
    if "case:yes" in q: f.add("case:yes")
    if "type:file" in q: f.add("type:file")
    if "-file:_test" in q: f.add("-file:_test")
    if re.search(r"(^| )file:\^", q): f.add("file:^dir/")
    if re.search(r"(^| )file:[^^]", q): f.add("file:name$")
    if q.startswith('"func '): f.add("func regex")
    elif q.startswith('"'): f.add('"text"')
    if re.match(r"\(\w+ or \w+\)", q): f.add("(a or b)")
    elif re.search(r"(^| )[A-Za-z_]\w*( |$)", re.sub(r'"(\\.|[^"\\])*"', "QUOTED:", q)): f.add("bare word")
    return f


def chat(nl, query):
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": nl},
                         {"role": "assistant", "content": query}]}


def main():
    src = os.path.join(DATA, "source", "old_split.jsonl")
    old = read_jsonl(src)
    assert len(old) == 2620 and len({e["query"] for e in old}) == 2620 and len({e["id"] for e in old}) == 2620

    dropped, items = Counter(), []
    for e in old:
        keep = []
        for nl in e["nl"]:
            m = missing(e, nl)
            if m:
                dropped[e["shape"]] += 1
            else:
                keep.append(nl)
        if keep:
            items.append({"id": e["id"], "kind": e["shape"], "repo": e["repo"], "query": e["query"],
                          "facts": e["facts"], "nl": keep, "old_split": e["split"]})
    by = defaultdict(list)
    for e in items:
        by[e["kind"]].append(e)
    assert set(by) == set(KINDS)

    for k in KINDS:
        # Test and valid never use the pilot's test queries. The pilot put every or_terms query in its
        # test set, so for that one kind this cannot hold; only its two held-out repos are avoided.
        def eligible(e):
            if e["repo"] in OLD_HELD_OUT_REPOS:
                return False
            return k == PILOT_KIND or e["old_split"] != "test"
        order = sorted((e for e in by[k] if eligible(e)), key=lambda e: h("split", e["query"]))
        assert len(order) >= N_TEST_Q + N_VALID_Q + 50, k
        for i, e in enumerate(order):
            e["split"] = "test" if i < N_TEST_Q else "valid" if i < N_TEST_Q + N_VALID_Q else "train"
        for e in by[k]:
            e.setdefault("split", "train")
    # a training query that equals a held-out query or request once case is ignored is left out
    lo = {x.lower() for e in items if e["split"] != "train" for x in [e["query"]] + e["nl"]}
    twins = [e["id"] for e in items if e["split"] == "train" and any(x.lower() in lo for x in [e["query"]] + e["nl"])]
    for e in items:
        if e["id"] in twins:
            e["split"] = "unused"
    for k in KINDS:
        # the "all" model drops 10% of every kind's training queries, so that it sees as many
        # queries as a model that lost one whole kind
        tr = sorted((e for e in by[k] if e["split"] == "train"), key=lambda e: h("drop", e["query"]))
        for i, e in enumerate(tr):
            e["dropped_from_all"] = i < round(len(tr) / 10)

    write_jsonl(os.path.join(DATA, "items.jsonl"), items)

    def requests(split):
        rows = [{"rid": f'{e["id"]}#{j}', "id": e["id"], "kind": e["kind"], "nl": nl, "gold": e["query"]}
                for e in items if e["split"] == split for j, nl in enumerate(e["nl"])]
        return sorted(rows, key=lambda r: h("order", r["rid"]))
    test, valid = requests("test"), requests("valid")
    write_jsonl(os.path.join(DATA, "test.jsonl"), test)
    write_jsonl(os.path.join(DATA, "valid.jsonl"), valid)

    n_train = {}
    for fold in FOLDS:
        hidden = fold[5:] if fold != "all" else None
        tr = [e for e in items if e["split"] == "train" and e["kind"] != hidden
              and not (fold == "all" and e["dropped_from_all"])]
        va = [e for e in items if e["split"] == "valid" and e["kind"] != hidden]
        rows = sorted(((h("row", e["id"] + nl), nl, e["query"]) for e in tr for nl in e["nl"]))
        vrows = sorted(((h("row", e["id"] + nl), nl, e["query"]) for e in va for nl in e["nl"]))
        d = os.path.join(DATA, "train", fold)
        write_jsonl(os.path.join(d, "train.jsonl"), [chat(nl, q) for _, nl, q in rows])
        write_jsonl(os.path.join(d, "valid.jsonl"), [chat(nl, q) for _, nl, q in vrows])
        n_train[fold] = {"queries": len(tr), "rows": len(rows), "valid_queries": len(va), "valid_rows": len(vrows)}

    # one worked example per kind for the big model, taken from the "all" model's training queries
    shots = {}
    for k in KINDS:
        c = [e for e in by[k] if e["split"] == "train" and not e["dropped_from_all"]]
        e = min(c, key=lambda e: h("shot", e["query"]))
        shots[k] = {"id": e["id"], "nl": e["nl"][0], "query": e["query"]}
    write_json(os.path.join(DATA, "shots.json"), shots)

    fam = {}
    for k in KINDS:
        ids = sorted({r["id"] for r in test if r["kind"] == k}, key=lambda i: h("bigfam", i))[:BIG_FAMILIAR_Q]
        fam[k] = set(ids)
    big = {}
    for k in KINDS:
        big["hide_" + k] = [r["rid"] for r in test if r["kind"] == k or r["id"] in fam[r["kind"]]]
    write_json(os.path.join(DATA, "big_requests.json"), big)

    feats = {k: Counter(f for e in by[k] for f in features(e["query"])) for k in KINDS}
    kinds = {}
    for k in KINDS:
        assert all(c == len(by[k]) for c in feats[k].values()), (k, feats[k])   # every query of a kind has one form
        others = set().union(*(feats[j] for j in KINDS if j != k))
        only = sorted(set(feats[k]) - others)
        kinds[k] = {"syntax": sorted(feats[k]), "syntax_no_other_kind_has": only, "new_syntax": bool(only),
                    "example": by[k][0]["query"]}
    write_json(os.path.join(DATA, "kinds.json"), kinds)

    # ---- asserts on what was written ----
    split_of = {e["id"]: e["split"] for e in items}
    kind_of_q = {e["query"]: e["kind"] for e in items}
    held = {r["gold"].lower() for r in test + valid}
    held_nl = {r["nl"].lower() for r in test + valid}
    assert len({r["nl"] for r in test + valid}) == len(test) + len(valid)
    for k in KINDS:
        assert len({r["id"] for r in test if r["kind"] == k}) == N_TEST_Q
        assert len({r["id"] for r in valid if r["kind"] == k}) == N_VALID_Q
    old_test = {e["id"] for e in old if e["split"] == "test"}
    assert not [r for r in test + valid if r["id"] in old_test and r["kind"] != PILOT_KIND]
    for fold in FOLDS:
        d = os.path.join(DATA, "train", fold)
        for part in ("train", "valid"):
            for r in read_jsonl(os.path.join(d, part + ".jsonl")):
                q, nl = r["messages"][2]["content"], r["messages"][1]["content"]
                assert fold == "all" or kind_of_q[q] != fold[5:], (fold, q)      # the hidden kind is really gone
                if part == "train":
                    assert q.lower() not in held and nl.lower() not in held_nl
        if fold != "all":
            shown = [k for k in KINDS if k != fold[5:]]
            assert len(shown) == 9
    qs = [n_train[f]["queries"] for f in FOLDS[1:]]
    assert abs(n_train["all"]["queries"] - sum(qs) / len(qs)) <= 5
    assert all(split_of[s["id"]] == "train" for s in shots.values())

    files = ["items.jsonl", "test.jsonl", "valid.jsonl", "shots.json", "big_requests.json", "kinds.json"] + \
            [f"train/{f}/{p}.jsonl" for f in FOLDS for p in ("train", "valid")]
    write_json(os.path.join(DATA, "manifest.json"), {
        "source_sha256": sha256(src), "requests_dropped_missing_fact": dict(dropped),
        "training_queries_unused_case_twins": twins,
        "queries_kept": {k: len(by[k]) for k in KINDS},
        "test_requests": dict(Counter(r["kind"] for r in test)), "valid_requests": dict(Counter(r["kind"] for r in valid)),
        "train": n_train, "big_requests": {f: len(v) for f, v in big.items()},
        "sha256": {f: sha256(os.path.join(DATA, f)) for f in files}})
    print(open(os.path.join(DATA, "manifest.json")).read()[:3600])


if __name__ == "__main__":
    main()
