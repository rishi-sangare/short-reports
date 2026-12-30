"""Build items, BM25 token counts and dense chunks. CPU only. Computes NO accuracy.

  python src/build.py gots       # 311 Go/TypeScript issues, copied read-only from the author's older project
  python src/build.py verified   # SWE-bench Verified, every repo at its base commit
  python src/build.py loc        # Loc-Bench V1, the primary set, every repo at its base commit; no dense chunks
"""
import ast, collections, json, os, pickle, posixpath, re, shutil, subprocess, sys, time, warnings
import numpy as np
from common import *
warnings.filterwarnings("ignore")
OLD = os.path.expanduser("~/Work/sleuth")

def clip(header, lines):
    """Same clipping as the old project: at most 60 lines, stop once past 2,400 characters (UTF-8 bytes)."""
    out, n = [header], len(header.encode("utf-8", "replace"))
    for l in lines[:MAX_LINES]:
        if n > MAX_CHARS: break
        out.append(l + "\n"); n += len(l.encode("utf-8", "replace")) + 1
    return "".join(out)

def py_defs(text):
    """[(start, end, kind, name)] of functions, methods and classes of 3+ lines; not functions nested in functions."""
    out = []
    def walk(body, cls):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                s = min([n.lineno] + [d.lineno for d in n.decorator_list]); name = f"{cls}.{n.name}" if cls else n.name
                kind = "class" if isinstance(n, ast.ClassDef) else "method" if cls else "function"
                if n.end_lineno - s + 1 >= MIN_LINES: out.append((s, n.end_lineno, kind, name))
                if kind == "class": walk(n.body, name)
            else:                                   # definitions inside if/try blocks at module or class level
                for f in ("body", "orelse", "finalbody"): walk(getattr(n, f, []) or [], cls)
                for h in getattr(n, "handlers", []): walk(h.body, cls)
    walk(ast.parse(text).body, ""); return out

def py_chunks(short, path, text):
    lines = text.split("\n")
    try: defs = py_defs(text); bad = False
    except (SyntaxError, ValueError, RecursionError): defs, bad = [], True
    ch = [clip(f"{short}/{path}\n{k} {n}\n", lines[s - 1:e]) for s, e, k, n in defs]
    return (ch or [clip(f"{short}/{path}\nfile\n", lines)]), bad

class Tok:
    """Token counts per file version, over one vocabulary per repository."""
    def __init__(self): self.vocab, self.docs = {}, {}
    def add(self, key, text):
        if key in self.docs: return
        c = collections.Counter(tokens(text)); v = self.vocab
        ids = np.fromiter((v.setdefault(w, len(v)) for w in c), np.int32, len(c))
        self.docs[key] = (ids, np.fromiter(c.values(), np.int32, len(c)))

def save(ds, items, toks, corpora, filechunks, texts, notes):
    os.makedirs(p("data", ds), exist_ok=True); os.makedirs(p("index", ds), exist_ok=True)
    write_jsonl(p("data", ds, "items.jsonl"), items)
    for repo, t in toks.items():
        with open(p("index", ds, repo.replace("/", "_") + ".pkl"), "wb") as h: pickle.dump({"vocab": t.vocab, "docs": t.docs}, h)
    with open(p("index", ds, "corpora.pkl"), "wb") as h: pickle.dump(corpora, h)          # item id -> [(path, blob)]
    with open(p("index", ds, "filechunks.pkl"), "wb") as h: pickle.dump(filechunks, h)    # (repo, path, blob) -> [chunk hash]
    write_jsonl(p("index", ds, "chunks.jsonl"), [{"h": k, "text": v} for k, v in sorted(texts.items())])
    json.dump(notes, open(p("data", ds, "build_notes.json"), "w"), indent=1)
    print(json.dumps(notes, indent=1))

def finish(iid, repo, commit, text, gold, allpaths, corpus, defs, gold_texts, extra):
    """Shared checks. Every gold file must be in the searched set, the edit must remove every gold mention."""
    cs = {x for x, _ in corpus}; assert gold and set(gold) <= cs, (iid, set(gold) - cs)
    R = Repo(allpaths); cond, facts = conditions(iid, text, gold, R, only_in_gold(defs, gold), cs, frozenset().union(*map(source_lines, gold_texts)))
    for k, t in cond.items():
        if k.startswith(("name_", "frame_", "other_lines_")): assert not split_mentions(t, gold, R)[0], (iid, k)
        else: assert k == "orig" or (split_mentions(t, gold, R)[0] and t != text), (iid, k)
    if not facts["named"]: assert cond["orig"] == cond["name_deleted"]
    assert len(cs) == len(corpus)
    return {"id": iid, "repo": repo, "commit": commit, "gold": sorted(gold), "n_files": len(cs), "cond": cond, **facts, **extra}

def gots():
    src = p("data", "raw", "gots"); os.makedirs(src, exist_ok=True)
    for a, b in (("eval/localization.jsonl", "localization.jsonl"), ("data/chunks.jsonl", "chunks.jsonl")):
        if not os.path.exists(f"{src}/{b}"): shutil.copyfile(f"{OLD}/{a}", f"{src}/{b}")
    raw = read_jsonl(f"{src}/localization.jsonl"); assert len(raw) == 311 and len({r["id"] for r in raw}) == 311
    chunks = collections.defaultdict(list); defs = collections.defaultdict(lambda: collections.defaultdict(set))
    for c in read_jsonl(f"{src}/chunks.jsonl"):
        chunks[c["repo"], c["path"]].append(c["text"]); defs[c["repo"]][c["name"].split(".")[-1].strip("()*`#")].add(c["path"])
    items, toks, corpora, fc, texts = [], {}, {}, {}, {}; notes = {"files": {}, "files_without_function_chunk": 0}
    for repo in sorted({r["repo"] for r in raw}):
        d = f"{OLD}/data/repos/{repo}"; head = git(d, "rev-parse", "HEAD").strip()
        tree = ls_tree(d, head); corpus = [(a, b) for a, b in tree if in_corpus(a, "gots", repo)]
        t = toks[repo] = Tok(); body = dict(read_blobs(d, {b for _, b in corpus})); notes["files"][repo] = len(corpus)
        for path, b in corpus:
            t.add(b, body[b]); t.add("path:" + path, path)
            ch = chunks.get((repo, path))
            if not ch: ch = [clip(f"{repo}/{path}\nfile\n", body[b].split("\n"))]; notes["files_without_function_chunk"] += 1
            hs = []
            for x in ch: h = sha(x); texts[h] = x; hs.append(h)
            fc[repo, path, b] = hs
        for r in raw:
            if r["repo"] != repo: continue
            corpora[r["id"]] = corpus
            items.append(finish(r["id"], repo, head, r["title"] + "\n" + r["body"], r["gold"], [a for a, _ in tree], corpus, defs[repo], [body[b] for a, b in corpus if a in set(r["gold"])],
                                {"old_tag": bool(r.get("leaky")), "created": r["created"]}))
        print(repo, len(corpus), "files", flush=True)
    assert len(items) == 311
    notes |= summary(items, texts); save("gots", items, toks, corpora, fc, texts, notes)

def commits_set(ds):
    """SWE-bench Verified or Loc-Bench: same fields, same rules, one base commit per issue."""
    import pyarrow.parquet as pq
    raw = pq.read_table(p("data", "raw", RAW[ds])).to_pylist(); assert len(raw) == {"verified": 500, "loc": 560}[ds] and len({r["instance_id"] for r in raw}) == len(raw)
    items, toks, corpora, fc, texts = [], {}, {}, {}, {}
    notes = {"excluded": [], "gold_not_searched": [], "unparsed_python_files": 0, "file_versions": 0}
    if ds == "loc":
        V = pq.read_table(p("data", "raw", RAW["verified"])).to_pylist(); vid = {r["instance_id"] for r in V}; vtx = {r["problem_statement"].strip() for r in V}; vrepo = {r["repo"] for r in V}; seen = {}; keep = []
        for r in sorted(raw, key=lambda r: r["instance_id"]):
            x = r["problem_statement"].strip(); d = repo_dir(ds, r["repo"])
            why = "also in Verified" if r["instance_id"] in vid or x in vtx else f"same text as {seen[x]}" if x in seen else None
            if not why and subprocess.run(["git", "-C", d, "cat-file", "-e", r["base_commit"] + "^{commit}"], capture_output=True).returncode: why = "base commit no longer public"
            if why: notes["excluded"].append([r["instance_id"], why])
            else: keep.append(r); seen[x] = r["instance_id"]
        raw = keep
    for repo in sorted({r["repo"] for r in raw}):
        t0 = time.time(); d = repo_dir(ds, repo); rows = [r for r in raw if r["repo"] == repo]; short = repo.split("/")[1]
        trees = {r["base_commit"]: ls_tree(d, r["base_commit"]) for r in rows}
        want = {b for tr in trees.values() for a, b in tr if in_corpus(a, ds, repo)}
        t = toks[repo] = Tok(); body = {}; bdefs = {}
        for b, x in read_blobs(d, sorted(want)): t.add(b, x); body[b] = x; bdefs[b] = set(PY_DEF.findall(x))
        for r in rows:
            tree = trees[r["base_commit"]]; have = {a for a, _ in tree}; corpus = [(a, b) for a, b in tree if in_corpus(a, ds, repo)]
            changed = sorted(set(re.findall(r"^diff --git a/(\S+) b/\S+$", r["patch"], re.M))); assert changed
            cs = {a for a, _ in corpus}; gold = [g for g in changed if g in cs]
            for g in changed:
                if g not in cs: notes["gold_not_searched"].append([r["instance_id"], g, "exists" if g in have else "new file"])
            if not gold: notes["excluded"].append([r["instance_id"], "no searched gold file"]); continue
            defs = collections.defaultdict(set)
            for a, b in corpus:
                t.add("path:" + a, a)
                for n in bdefs[b]: defs[n].add(a)
                if ds == "verified" and (repo, a, b) not in fc:
                    ch, bad = py_chunks(short, a, body[b]); notes["unparsed_python_files"] += bad; hs = []
                    for x in ch: h = sha(x); texts[h] = x; hs.append(h)
                    fc[repo, a, b] = hs
            corpora[r["instance_id"]] = corpus; extra = {"created": r["created_at"]}
            if ds == "loc": extra |= {"category": r["category"], "repo_in_verified": repo in vrepo}
            items.append(finish(r["instance_id"], repo, r["base_commit"], r["problem_statement"], gold, [a for a, _ in tree], corpus, defs, [body[b] for a, b in corpus if a in set(gold)], extra))
        print(f"{repo}: {len(rows)} issues, {len(want)} file versions, {len(texts)} chunks so far, {time.time()-t0:.0f}s", flush=True)
    notes["file_versions"] = len({(i["repo"], *ab) for i in items for ab in corpora[i["id"]]}); notes |= summary(items, texts); save(ds, items, toks, corpora, fc, texts, notes)

def summary(items, texts):
    """Counts only. No ranking exists yet when this runs."""
    nm = [i for i in items if i["named"]]; by = collections.defaultdict(lambda: [0, 0])
    for i in items: by[i["repo"]][0 if i["named"] else 1] += 1
    ot = [i for i in items if not i["named"]]; cnt = lambda f: {"named": sum(map(f, nm)), "other": sum(map(f, ot))}; med = lambda x: float(np.median([i["n_words"] for i in x]))
    return {"repos": len(by), "repos_with_both": sum(a > 0 and b > 0 for a, b in by.values()), "gold_line_left_after_name_deleted": cnt(lambda i: i["gold_line_left"] > 0), "gold_frame_header": cnt(lambda i: i["frame_heads"] > 0),
            "traceback": cnt(lambda i: i["has_traceback"]), "changed_by_frame_deletion_beyond_name": cnt(lambda i: i["lines_cut"] > 0), "lines_control_possible": cnt(lambda i: i["lines_control_ok"]),
            "module_path_left": cnt(lambda i: i["module_left"]), "median_words": {"named": med(nm), "other": med(ot)}, "named_by_init_only": sum(all(g.endswith("__init__.py") for g in i["gold_mentions"]) for i in nm),
            **({"category": dict(collections.Counter(f"{i['category']}|{'named' if i['named'] else 'other'}" for i in items)), "issues_from_verified_repos": sum(i["repo_in_verified"] for i in items)} if "category" in items[0] else {}),
            "items": len(items), "named": len(nm), "other": len(items) - len(nm), "by_repo_named_other": dict(by),
            "one_gold_file": sum(len(i["gold"]) == 1 for i in items), "more_than_5_gold": sum(len(i["gold"]) > 5 for i in items),
            "named_with_other_name_control": sum(i["placebo_ok"] for i in nm), "named_unique_pointer": sum(i["unique_pointer"] for i in nm),
            "named_stem_still_in_text": sum(bool(i["stem_left"]) for i in nm), "named_gold_symbol_still_in_text": sum(bool(i["symbols_left"]) for i in nm),
            "other_stem_in_text": sum(bool(i["stem_left"]) for i in items if not i["named"]), "other_gold_symbol_in_text": sum(bool(i["symbols_left"]) for i in items if not i["named"]),
            "unique_chunks": len(texts), "chunk_chars": sum(map(len, texts.values()))}

if __name__ == "__main__": gots() if sys.argv[1] == "gots" else commits_set(sys.argv[1])
