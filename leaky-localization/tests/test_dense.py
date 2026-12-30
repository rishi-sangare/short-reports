import json, os, pickle, sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import common, rank_dense

def test_dense_matches_brute_force(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ROOT", str(tmp_path)); rng = np.random.default_rng(0); u = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)
    C = u(rng.normal(size=(9, 8))); Q = u(rng.normal(size=(2, 8))); files = ["a.go", "b.go", "c.go"]; hs = {f: [f"h{3*i+j}" for j in range(3)] for i, f in enumerate(files)}; hs["c.go"] = ["h8", "h0"]
    d = tmp_path / "index" / "gots"; (d / "vec").mkdir(parents=True); (tmp_path / "data" / "gots").mkdir(parents=True)
    order = [f"h{i}" for i in (4, 1, 0, 8, 7, 2, 3, 6, 5)]; json.dump(order, open(d / "vec/chunk_order.json", "w"))         # stored in another order, over two shards
    V = C[[int(h[1:]) for h in order]].astype(np.float16); np.save(d / "vec/chunk_0000.npy", V[:5]); np.save(d / "vec/chunk_0001.npy", V[5:])
    cond = {"orig": "text one", "name_deleted": "text two"}; json.dump([common.sha(t) for t in cond.values()], open(d / "vec/query_order.json", "w")); np.save(d / "vec/query_0000.npy", Q.astype(np.float16))
    pickle.dump({"i": [(f, "b") for f in files]}, open(d / "corpora.pkl", "wb")); pickle.dump({("r", f, "b"): hs[f] for f in files}, open(d / "filechunks.pkl", "wb"))
    common.write_jsonl(str(tmp_path / "data/gots/items.jsonl"), [{"id": "i", "repo": "r", "commit": "x", "gold": ["b.go"], "cond": cond}])
    monkeypatch.setattr(sys, "argv", ["x", "gots"]); rank_dense.main(); r = common.read_jsonl(str(tmp_path / "raw/gots/dense.jsonl"))[0]["res"]
    for j, c in enumerate(cond):
        best = {f: max(float(C[int(h[1:])] @ Q[j]) for h in hs[f]) for f in files}; want = sorted(files, key=lambda f: -best[f])
        assert r[f"dense|{c}"]["top"] == want and r[f"dense|{c}"]["gold_rank"]["b.go"] == want.index("b.go") + 1
