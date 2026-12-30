"""Fetch the public repositories of one set, only at the base commits and without big files. Nothing in them is ever run.

  python src/fetch_repos.py verified|loc
The first Verified build used full bare clones for 11 repositories and this method for matplotlib. git checks every object by its hash, so the files are the same.
No login is used: credential helpers and prompts are switched off. A repository or commit that is no longer public is printed as MISSING."""
import collections, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
from common import p, RAW, repo_dir
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "true"}
OPT = ["-c", "http.version=HTTP/1.1", "-c", "credential.helper=", "-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=120", "-c", "gc.auto=0"]

def has(d, c): return subprocess.run(["git", "-C", d, "cat-file", "-e", c + "^{commit}"], capture_output=True, env={**ENV, "GIT_NO_LAZY_FETCH": "1"}).returncode == 0

def one(job):
    ds, repo, commits = job; d = repo_dir(ds, repo); err = ""
    if not os.path.exists(d):
        subprocess.run(["git", "init", "-q", "--bare", d], check=True)
        subprocess.run(["git", "-C", d, "remote", "add", "origin", f"https://github.com/{repo}.git"], check=True)
    def get(cs):
        r = subprocess.run(["git", "-C", d, *OPT, "fetch", "-q", "--no-tags", "--depth", "1", "--filter=blob:limit=300k", "origin", *cs], capture_output=True, env=ENV, text=True); return r.stderr[-200:] if r.returncode else ""
    for tries in range(2):
        cs = [c for c in sorted(commits) if not has(d, c)]
        for i in range(0, len(cs), 10):
            if get(cs[i:i + 10]):                       # one lost commit fails the whole batch, so go one by one
                for c in cs[i:i + 10]: err = get([c]) or err
    miss = [c for c in sorted(commits) if not has(d, c)]
    print("ok" if not miss else f"MISSING {miss} {err!r}", repo, len(commits), "commits", flush=True)

if __name__ == "__main__":
    ds = sys.argv[1]; want = collections.defaultdict(set)
    for r in pq.read_table(p("data", "raw", RAW[ds])).to_pylist(): want[r["repo"]].add(r["base_commit"])
    os.makedirs(os.path.dirname(repo_dir(ds, "x/y")), exist_ok=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one, [(ds, r, c) for r, c in sorted(want.items())]))
