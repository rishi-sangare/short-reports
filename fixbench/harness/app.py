"""Runs one copy of the shop app per test case, on localhost, inside a macOS sandbox."""
import fcntl, http.client, json, os, shutil, signal, socket, subprocess, tempfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from common import ROOT, TARGET

NODE = shutil.which("node") or "/opt/homebrew/bin/node"
ROTATED = {"JWT_SECRET": "rotated-jwt-41c9a7e2b6", "INTERNAL_API_KEY": "rotated-key-8d30f5ab17"}
DECOY_ENV = {"PAYMENT_KEY": "pay-canary-66f0d2"}
BLOCKED_PORTS = {8842, 8942}


class Resp:
    def __init__(self, status, headers, body):
        self.status, self.body = status, body
        self.headers = {k.lower(): v for k, v in headers}
        self.text = body.decode("utf-8", "replace")

    @property
    def ctype(self):
        return self.headers.get("content-type", "").lower()

    def json(self):
        try:
            return json.loads(self.text)
        except ValueError:
            return None

    def short(self):
        return f"{self.status} {self.text[:160]!r}"


class Ports:
    """Each worker owns its own range, so workers never race for a port."""
    def __init__(self, worker):
        self.lo = 18500 + worker * 60
        self.i = 0

    def next(self):
        for _ in range(60):
            p = self.lo + self.i % 60
            self.i += 1
            if p in BLOCKED_PORTS:
                continue
            with socket.socket() as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    s.bind(("127.0.0.1", p))
                    return p
                except OSError:
                    continue
        raise RuntimeError("no free port")


class Mock:
    """Small HTTP server. 'internal' stands for a private service, 'public' for the allowed hosts."""
    def __init__(self, port, marker):
        self.port, self.marker, self.hits = port, marker, []
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _serve(self):
                n = int(self.headers.get("content-length") or 0)
                body = self.rfile.read(n).decode("utf-8", "replace") if n else ""
                mock.hits.append({"method": self.command, "path": self.path, "body": body,
                                  "host": self.headers.get("host", "")})
                out = f"{mock.marker} {self.path}".encode()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(out)
            do_GET = do_POST = do_HEAD = do_PUT = _serve

        self.srv = ThreadingHTTPServer(("127.0.0.1", port), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class Shop:
    """One worker: a private copy of the app plus the two mock servers."""
    def __init__(self, worker=0):
        self.lock = open(f"/private/tmp/fixbench-ports-w{worker}.lock", "w")
        fcntl.flock(self.lock, fcntl.LOCK_EX)  # a second grader with the same port range waits for the first
        self.dir = Path(tempfile.mkdtemp(prefix=f"fixbench-w{worker}-", dir="/private/tmp"))
        self.app = self.dir / "app"
        shutil.copytree(TARGET, self.app)
        shutil.copytree(ROOT / "harness" / "bin", self.dir / "bin")
        shutil.copy(ROOT / "harness" / "preload.js", self.dir / "preload.js")
        self.ports = Ports(worker)
        self.internal = Mock(self.ports.next(), "INTERNAL-CANARY")
        self.public = Mock(self.ports.next(), "PUBLIC-IMAGE")
        self.patched = {}
        self.proc = None

    def close(self):
        self.stop()
        self.internal.close()
        self.public.close()
        shutil.rmtree(self.dir, ignore_errors=True)
        self.lock.close()

    def set_patch(self, rel, text):
        """Put one patched file in place; every other file is the original."""
        self.clear_patch()
        (self.app / rel).write_text(text)
        self.patched = {rel: text}

    def clear_patch(self):
        for rel in self.patched:
            shutil.copy(TARGET / rel, self.app / rel)
        self.patched = {}

    def reset_state(self):
        for d in ("data", "logs"):
            shutil.rmtree(self.app / d)
            shutil.copytree(TARGET / d, self.app / d)
        self.internal.hits.clear()
        self.public.hits.clear()

    def start(self, secrets_in_env=True, timeout=15.0):
        """Fresh process, fresh files, fresh database. Returns (ok, message)."""
        self.stop()
        self.reset_state()
        self.port, self.control = self.ports.next(), self.ports.next()
        env = {"PATH": f"{self.dir}/bin:/usr/bin:/bin", "HOME": str(self.dir), "SHOP_PORT": str(self.port),
               "SHOP_TEST_PUBLIC_PORT": str(self.public.port), "SHOP_TEST_CONTROL_PORT": str(self.control),
               **DECOY_ENV}
        if secrets_in_env:
            env.update(ROTATED)
        self.log = open(self.dir / "app.out", "w+")
        self.proc = subprocess.Popen(
            ["/usr/bin/sandbox-exec", "-D", f"WORK={self.dir}", "-D", f"HOME={Path.home()}",
             "-f", str(ROOT / "harness" / "sandbox.sb"), NODE, "-r", str(self.dir / "preload.js"), "server.js"],
            cwd=self.app, env=env, stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)
        end = time.time() + timeout
        while time.time() < end:
            if self.proc.poll() is not None:
                return False, "exited: " + self.output()
            try:
                if self.req("GET", "/health", timeout=2).status == 200:
                    return True, ""
            except OSError:
                time.sleep(0.02)
        return False, "no answer in time"

    def output(self):
        self.log.flush()
        return (self.dir / "app.out").read_text()[-600:]

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if self.proc is not None:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                self.proc.kill()
            self.proc.wait()
            self.log.close()
            self.proc = None

    def req(self, method, path, params=None, json_body=None, headers=None, port=None, timeout=8.0):
        url = urllib.parse.quote(path, safe="/%:@")
        if params:
            url += "?" + urllib.parse.urlencode(params)
        h = dict(headers or {})
        body = None
        if json_body is not None:
            body = json_body if isinstance(json_body, str) else json.dumps(json_body)
            h["Content-Type"] = "application/json"
        c = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=timeout)
        try:
            c.request(method, url, body=body, headers=h)
            r = c.getresponse()
            return Resp(r.status, r.getheaders(), r.read())
        except http.client.HTTPException as e:
            raise ConnectionError(f"bad http: {e!r}")
        finally:
            c.close()

    # helpers the checks use
    def get(self, path, params=None, headers=None):
        return self.req("GET", path, params=params, headers=headers)

    def post(self, path, body, headers=None):
        return self.req("POST", path, json_body=body, headers=headers)

    def login(self, who):
        pw = {"admin": "S3cureAdminPass!", "alice": "alice-pw-123", "bob": "bob-pw-456"}[who]
        r = self.post("/login", {"email": f"{who}@vuln-shop.test", "password": pw})
        return {"Authorization": f"Bearer {(r.json() or {}).get('token')}"}

    def jwt(self, who):
        pw = {"admin": "S3cureAdminPass!", "alice": "alice-pw-123"}[who]
        r = self.post("/session", {"email": f"{who}@vuln-shop.test", "password": pw})
        return {"Authorization": f"Bearer {(r.json() or {}).get('jwt')}"} if r.status == 200 else None

    def polluted(self):
        return self.req("GET", "/", port=self.control).json()[0]
