"""Fetches the four pinned models into the normal Hugging Face cache. Safe to stop and start: big files resume.

download.py --check KEY   only says (exit 0 or 1) whether that model is complete; no network

Each big file is checked against the SHA-256 that Hugging Face lists before it is used."""
import fcntl, hashlib, json, os, subprocess, sys, time
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_url, snapshot_download
from huggingface_hub.constants import HF_HUB_CACHE


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def ready(m):
    """True if every file of the pinned version is in the cache. Big files get their final name only after the checksum."""
    try:
        d = Path(snapshot_download(m["repo"], revision=m["revision"], local_files_only=True))
        index = d / "model.safetensors.index.json"
        need = set(json.loads(index.read_text())["weight_map"].values()) if index.exists() else {"model.safetensors"}
        return all((d / f).exists() for f in {"config.json", "tokenizer_config.json", *need})
    except (OSError, ValueError):
        return False


def main():
    if sys.argv[1:2] == ["--check"]:
        ok = all(ready(m) for m in json.loads((Path(__file__).parent / "models.json").read_text()) if m["key"] == sys.argv[2])
        print(sys.argv[2], "is downloaded" if ok else "is NOT downloaded yet")
        sys.exit(0 if ok else 1)
    lock = open(Path(__file__).parent.parent / "raw" / "download.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)  # a second copy waits for the first
    models = json.loads((Path(__file__).parent / "models.json").read_text())
    for m in models:
        blobs = Path(HF_HUB_CACHE) / ("models--" + m["repo"].replace("/", "--")) / "blobs"
        blobs.mkdir(parents=True, exist_ok=True)
        info = HfApi().model_info(m["repo"], revision=m["revision"], files_metadata=True)
        for f in info.siblings:
            if not f.lfs or f.size < 50_000_000 or (blobs / f.lfs.sha256).exists():
                continue
            part = blobs / f"{f.lfs.sha256}.fixbench.part"
            stuck = 0
            while not part.exists() or part.stat().st_size < f.size:
                have = part.stat().st_size if part.exists() else 0
                print(time.strftime("%H:%M:%S"), m["key"], f.rfilename, f"{have / 1e9:.2f} of {f.size / 1e9:.2f} GB", flush=True)
                subprocess.run(["curl", "-sSL", "--fail", "-C", "-", "--max-time", "600", "--speed-limit", "1000",
                                "--speed-time", "60", "-o", str(part), hf_hub_url(m["repo"], f.rfilename, revision=m["revision"])])
                stuck = 0 if part.exists() and part.stat().st_size > have else stuck + 1
                if stuck == 20:
                    sys.exit(f"{m['key']}: no new bytes in 20 tries; run again later")
                time.sleep(15 if stuck else 1)
            if sha256(part) != f.lfs.sha256:
                part.unlink()
                sys.exit(f"{m['key']} {f.rfilename}: wrong checksum, deleted; run again")
            os.replace(part, blobs / f.lfs.sha256)
        print(m["key"], "ready", snapshot_download(m["repo"], revision=m["revision"]), flush=True)
    print("ALL MODELS READY", flush=True)


if __name__ == "__main__":
    main()
