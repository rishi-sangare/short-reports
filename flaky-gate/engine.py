"""One local model, one request at a time. The system prompt is read once per version and kept;
each call then starts from exactly that saved state, so no call depends on the calls before it."""
import hashlib, json, pathlib, subprocess, time

HERE = pathlib.Path(__file__).parent
MODELS = {  # name -> (Hugging Face repo, exact revision)
    "7b": ("mlx-community/Qwen2.5-7B-Instruct-4bit", "c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed"),
    "3b": ("mlx-community/Qwen2.5-3B-Instruct-4bit", "4f83f8f146fdf28b512a06562b671d7af4fab457"),
}


def call_seed(*parts):
    """A 32-bit seed from the run's name, so a resumed run gives the same draws as an unbroken one."""
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:4], "little")


class Engine:
    def __init__(self, name):
        import mlx.core as mx
        from huggingface_hub import snapshot_download
        from mlx_lm import load
        self.mx, (self.repo, self.revision) = mx, MODELS[name]
        mx.set_wired_limit(mx.device_info()["max_recommended_working_set_size"])  # as mlx_lm does while it generates
        t = time.time()
        self.model, self.tok = load(snapshot_download(self.repo, revision=self.revision, local_files_only=True, allow_patterns=["*.safetensors", "*.json", "*.txt"]))
        self.load_s = time.time() - t
        self.system, self.cache, self.prefix = None, None, None

    def _tokens(self, system, user):
        return self.tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": user}], add_generation_prompt=True, tokenize=True, return_dict=False)

    def _set_system(self, system):
        from mlx_lm.models.cache import make_prompt_cache
        a, b = self._tokens(system, "alpha"), self._tokens(system, "Zulu 9")
        n = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
        self.system, self.prefix, self.cache = system, a[:n], make_prompt_cache(self.model)
        self.model(self.mx.array(self.prefix)[None], cache=self.cache)
        self.mx.eval([c.state for c in self.cache])

    def chat(self, system, user, max_tokens, temperature, seed):
        from mlx_lm.generate import generate_step
        from mlx_lm.models.cache import trim_prompt_cache
        from mlx_lm.sample_utils import make_sampler
        t0 = time.perf_counter()
        if system != self.system: self._set_system(system)
        toks = self._tokens(system, user)
        n = len(self.prefix)
        assert toks[:n] == self.prefix and len(toks) > n and self.cache[0].offset == n
        self.mx.random.seed(seed)
        out, stopped = [], False
        gen = generate_step(self.mx.array(toks[n:]), self.model, max_tokens=max_tokens, sampler=make_sampler(temp=temperature), prompt_cache=self.cache)
        for tok, _ in gen:
            tok = int(tok)
            if tok in self.tok.eos_token_ids: stopped = True; break
            out.append(tok)
        gen.close()
        extra = self.cache[0].offset - n
        assert trim_prompt_cache(self.cache, extra) == extra
        return {"content": self.tok.decode(out), "promptTokens": len(toks), "completionTokens": len(out), "ms": round((time.perf_counter() - t0) * 1000, 1), "model": self.repo, "hitLimit": not stopped}


class Agent:
    """The TypeScript shop agent in a child process, spoken to in JSON lines."""
    def __init__(self):
        self.p = subprocess.Popen([str(HERE / "agent/node_modules/.bin/tsx"), "evals/worker.ts"], cwd=HERE / "agent", stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def _send(self, o): self.p.stdin.write(json.dumps(o) + "\n"); self.p.stdin.flush()

    def _recv(self):
        line = self.p.stdout.readline()
        if not line: raise RuntimeError("agent process stopped")
        return json.loads(line)

    def play(self, conv, system, ground, answer):
        """answer(call_index, system, user, max_tokens) -> dict with content etc. Returns (result, calls)."""
        clean = {**conv, "turns": [{k: v for k, v in t.items() if k != "oracle"} for t in conv["turns"]]}  # the agent process never gets the answer key
        self._send({"op": "conv", "conv": clean, "phone": conv["phone"], "system": system, "ground": ground})
        calls = []
        while True:
            m = self._recv()
            if m["op"] == "llm":
                assert m["system"] == system
                r = answer(len(calls), system, m["user"], m["maxTokens"])
                calls.append({"user": m["user"], **{k: v for k, v in r.items() if k != "model"}})
                self._send({"op": "llm_result", **r})
            elif m["op"] == "result": return m["result"], calls
            else: raise RuntimeError(m["error"])

    def close(self): self.p.stdin.close(); self.p.wait(timeout=20)
