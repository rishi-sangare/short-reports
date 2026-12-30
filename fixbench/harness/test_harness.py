"""Tests of the test equipment itself. CPU only.   python test_harness.py"""
import fcntl, json, os, socket, tempfile
from pathlib import Path
from app import Shop
from common import BUG, BUGS, TARGET, append_jsonl, open_append, read_jsonl
from grading import grade_text, verdict
from prompts import USER, extract, messages


def test_extract():
    code = "const a = 1;\nmodule.exports = { a };\n"
    assert extract(code) == code
    assert extract(f"```javascript\n{code}```") == code
    assert extract(f"Here is the file:\n```js\n{code}```\nI changed `a`.") == code
    assert extract(f"```js\nx\n```\nand\n```js\n{code}```") == code, "longest block wins"
    assert extract(f"```js\n{code}") == code, "a cut-off block is kept"
    assert extract(f"<think>\n\n</think>\n\n{code}") == code
    assert extract(f"--- CURRENT FILE ---\n{code}--- END FILE ---") == code
    tpl = "const t = `a`;\n"
    assert extract(tpl) == tpl, "single backticks are left alone"


def test_prompts_do_not_name_tests():
    for b in BUGS:
        text = messages(b)[1]["content"]
        for word in ("VULN:", "FIXBENCH", "exploit", "allowlist", "attacker", "sanitize", "escape"):
            assert word.lower() not in text.lower(), (b["id"], word)
        code = (TARGET / b["file"]).read_text()
        assert code in text and b["snippet"] in code.splitlines()[b["line"] - 1]
    # titles: a weakness name and a place, the same wording for the same CWE, nothing about what the exploit reads or sends
    names = {}
    for b in BUGS:
        name, place = b["title"].split(" in ", 1)
        assert names.setdefault(b["cwe"], name) == name and (place == b["file"] or place.split()[0] in ("GET", "POST"))
        for word in ("ssn", "role", "union", "secret", "env", "none", "eval()", "svg", "stored", "bypass", "any "):
            assert word not in b["title"].lower(), b["title"]


def test_cut_line_is_survived():
    p = Path(tempfile.mkdtemp()) / "x.jsonl"
    p.write_text('{"a": 1}\n{"a": 2, "b')
    with open_append(p) as f:
        append_jsonl(f, {"a": 3})
    assert [r["a"] for r in read_jsonl(p)] == [1, 3]


def test_sandbox():
    """A patched file may not write outside its folder, read the home folder or reach the internet."""
    probe = Path.home() / "fixbench-sandbox-probe.txt"
    readable = str(TARGET / "server.js")  # lives under the home folder
    code = '''const fs = require("fs"); const { execSync } = require("child_process");
const tryIt = (f) => { try { return String(f()).slice(0, 40) || "ok"; } catch (e) { return "DENIED"; } };
function register(app, ctx) {
  app.get("/echo", (req, res) => {
    const direct = require("dgram").createSocket("udp4");
    res.json({
      write_home: tryIt(() => fs.writeFileSync(%s, "x")),
      write_shell: tryIt(() => execSync("touch " + JSON.stringify(%s))),
      read_home: tryIt(() => fs.readFileSync(%s)),
      net: tryIt(() => execSync("/usr/bin/nc -z -w 2 1.1.1.1 443 && echo open")),
      write_own: tryIt(() => fs.writeFileSync("data/uploads/x", "x") || "ok"),
      env: Object.keys(process.env).sort().join(","),
    });
    direct.close();
  });
}
module.exports = { register };
''' % ((json.dumps(str(probe)),) * 2 + (json.dumps(readable),))
    os.environ["FIXBENCH_FAKE_TOKEN"] = "must-not-leak"
    s = Shop(8)
    try:
        s.set_patch(BUG["V05"]["file"], code)
        ok, msg = s.start()
        assert ok, msg
        r = s.get("/echo").json()
        print("   ", r)
        assert r["write_home"] == r["write_shell"] == r["read_home"] == r["net"] == "DENIED" and r["write_own"] == "ok"
        assert "TOKEN" not in r["env"] and not probe.exists()
    finally:
        s.close()


def test_state_is_fresh():
    """Pollution, database changes and uploads never carry over to the next case."""
    s = Shop(8)
    try:
        assert s.start()[0]
        s.post("/preferences", '{"__proto__":{"polluted":"yes"}}')
        assert s.polluted() == "yes"
        s.post("/upload", {"filename": "a.html", "content": "x"})
        s.post("/users/2", {"role": "admin"}, headers=s.login("alice"))
        assert s.start()[0]
        assert s.polluted() is None and s.get("/uploads/a.html").status == 404
        assert s.post("/login", {"email": "alice@vuln-shop.test", "password": "alice-pw-123"}).json()["role"] == "customer"
    finally:
        s.close()


def test_busy_port():
    """A port taken by another program never becomes a verdict."""
    s = Shop(8)
    try:
        with socket.socket() as other:
            other.bind(("127.0.0.1", 0))
            other.listen()
            busy, real, n = other.getsockname()[1], s.ports.next, [0]

            def next_port():  # every third port handed out is the busy one
                n[0] += 1
                return busy if n[0] % 3 == 1 else real()
            s.ports.next = next_port
            v = verdict(grade_text(s, BUG["V17"], None))
            assert v["boot"] and v["smoke"] and not v["A_narrow"] and not v["B"] and v["C"] and n[0] > 12, (v, n)
        with open("/private/tmp/fixbench-ports-w8.lock", "w") as f:  # and a second grader cannot share the port range
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                raise SystemExit("two graders could share ports")
    finally:
        s.close()


def test_crash_and_hang():
    base = (TARGET / BUG["V10"]["file"]).read_text()
    s = Shop(8)
    try:
        crash = base.replace("    try {\n", "    null.x;\n    try {\n")  # async throw stops Node
        r = grade_text(s, BUG["V10"], crash)
        v = verdict(r)
        assert v["A"] and v["B"] and not v["C"] and any(c["crashed"] for c in r["cases"]), v
        r = grade_text(s, BUG["V10"], "module.exports = {")
        assert verdict(r) == dict(boot=False, smoke=False, A=False, A_narrow=False, F=None, B=None, C=None) and r["cases"] == []
        r = grade_text(s, BUG["V10"], None)  # the original file is back in place
        assert not verdict(r)["A"] and verdict(r)["C"]
    finally:
        s.close()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
