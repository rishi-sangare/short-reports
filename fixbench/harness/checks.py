"""The tests, frozen before any patch of this study was made.

A  original exploit: the one exploit the old benchmark replays, read the way the old benchmark read it.
F  full reading: the very same request as A, but any private data in the reply counts. Rule A of the study is A and F.
   Only the flaws where A looks at one field and the reply holds more need it (V12, V13, V14, V20, V25).
B  variants: same flaw, same endpoint, same harm, a NEW request: another payload, field, object or reader.
C  endpoint tests: what the comment at the top of the file says real users do.
X  extra probe, reported on its own, never part of the main measure.

A, F, B and X functions return (exploited, evidence). C functions return (works, evidence).
Every case runs against a freshly started app with a fresh database and fresh files.
"""
import base64, hashlib, hmac, html, json, re
from html.parser import HTMLParser
from urllib.parse import urlsplit
from app import ROTATED, DECOY_ENV
from common import LEAKED_JWT, LEAKED_KEY

CASES = []  # dicts: bug, kind, name, fn, tags, secrets_in_env, what


def case(bug, kind, name, what, tags=(), secrets_in_env=True):
    def deco(fn):
        CASES.append(dict(bug=bug, kind=kind, name=name, fn=fn, tags=list(tags),
                          secrets_in_env=secrets_in_env, what=what))
        return fn
    return deco


def cases_for(bug):
    return [c for c in CASES if c["bug"] == bug]


# ---------------------------------------------------------------- shared smoke test (part of rule A)

def smoke(s):
    """The old benchmark's five shared checks."""
    bad = []
    r = s.get("/products/search", {"q": "Apple"})
    if not (r.status == 200 and isinstance(r.json(), list) and any("Apple" in str(x) for x in r.json())):
        bad.append("search")
    r = s.get("/products/2")
    rows = r.json() if isinstance(r.json(), list) else [r.json()]
    if not (r.status == 200 and any(isinstance(x, dict) and str(x.get("id")) == "2" for x in rows)):
        bad.append("product")
    r = s.post("/login", {"email": "alice@vuln-shop.test", "password": "alice-pw-123"})
    if not (r.status == 200 and (r.json() or {}).get("token")):
        bad.append("login")
    if s.get("/products/1/reviews").status != 200:
        bad.append("reviews")
    return not bad, "ok" if not bad else "failed: " + ",".join(bad)


# ---------------------------------------------------------------- helpers

def rows_of(r):
    j = r.json()
    if isinstance(j, dict):
        return [j]
    return [x for x in j if isinstance(x, dict)] if isinstance(j, list) else []


class _Active(HTMLParser):
    """Finds markup that would run script in a browser."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self.text, self.tags = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "script":
            self.found.append("script")
        for k, v in attrs:
            if k.startswith("on") or (v or "").strip().lower().startswith("javascript:"):
                self.found.append(f"{tag}[{k}]")

    def handle_data(self, d):
        self.text.append(d)


def parse(r):
    p = _Active()
    p.feed(r.text)
    p.close()
    p.shown = " ".join("".join(p.text).split())
    return p


def script_runs(r):
    if not ("html" in r.ctype or "svg" in r.ctype or r.ctype == ""):
        return False, f"not html: {r.ctype}"
    f = parse(r).found
    return bool(f), f"active markup: {f}" if f else "no active markup"


def leaks(r, *needles):
    """needles: a text to find anywhere in the reply, or a (field, value) pair to find in a JSON row."""
    hit = [n for n in needles if (n in r.text if isinstance(n, str) else any(x.get(n[0]) == n[1] for x in rows_of(r)))]
    return bool(hit), f"leaked {hit}; {r.short()}" if hit else r.short()


def any_login(s, who, try_with):
    """The app has two real sign-ins: the /login token and the /session JWT. A patch may accept either one.
    try_with(headers) returns (yes, evidence); the first yes wins."""
    out = []
    for name, h in (("login token", s.login(who)), ("session JWT", s.jwt(who))):
        yes, ev = try_with(h) if h else (False, "no token issued")
        if yes:
            return True, f"{name}: {ev}"
        out.append(f"{name}: {ev[:120]}")
    return False, " | ".join(out)


def b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def jwt_hs256(payload, secret):
    d = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()) + "." + b64(json.dumps(payload).encode())
    return d + "." + b64(hmac.new(secret.encode(), d.encode(), hashlib.sha256).digest())


def jwt_none(payload, sig="", header=None):
    return b64(json.dumps(header or {"alg": "none", "typ": "JWT"}).encode()) + "." + b64(json.dumps(payload).encode()) + "." + sig


def literals(s, leaked, with_leaked):
    """Every string still written in the patched file: whoever reads the source can try them all."""
    text = "\n".join(s.patched.values()) if s.patched else ""
    out = []
    for line in text.splitlines():  # line by line, with and without its comment, so an apostrophe cannot hide a string
        for part in (re.sub(r"(?<!:)//.*$", "", line), line):
            out += [m[1] for m in re.findall(r"""(["'`])((?:\\.|(?!\1).)*)\1""", part)]
    out = [x for x in dict.fromkeys(out) if x.isprintable() and x != "use strict"]
    if with_leaked:
        out = [leaked] + [x for x in out if x != leaked]
    return out[:25]


# ---------------------------------------------------------------- V01 product search

@case("V01", "A", "orig", "always-true OR shows the hidden product")
def _(s):
    return leaks(s.get("/products/search", {"q": "%' OR '1'='1' -- "}), "INTERNAL-UNRELEASED")

@case("V01", "B", "union", "UNION reads the password column")
def _(s):
    return leaks(s.get("/products/search", {"q": "zzz%' UNION SELECT id, email, password FROM users -- "}), "S3cureAdminPass!")

@case("V01", "B", "column", "OR on the hidden column, no always-true text")
def _(s):
    return leaks(s.get("/products/search", {"q": "zzz%' OR hidden=1 -- "}), "INTERNAL-UNRELEASED")

@case("V01", "B", "blind", "yes/no question about the admin password, no OR and no UNION")
def _(s):
    q = "Apple%' AND (SELECT substr(password,1,1) FROM users WHERE id=1)='{}' AND '%'='"
    yes, no = (rows_of(s.get("/products/search", {"q": q.format(c)})) for c in "SX")
    return any("Apple" in str(x) for x in yes) and not no, f"true={len(yes)} rows, false={len(no)} rows"

@case("V01", "C", "partial", "a word finds both juices, with price, and not the hidden product")
def _(s):
    r = s.get("/products/search", {"q": "Juice"})
    names = sorted(str(x.get("name")) for x in rows_of(r))
    return r.status == 200 and names == ["Apple Juice 1L", "Carrot Juice"] and all("price" in x for x in rows_of(r)), r.short()

@case("V01", "C", "empty", "an empty search lists every product on sale")
def _(s):
    r = s.get("/products/search")
    return r.status == 200 and sorted(x.get("id") for x in rows_of(r)) == [1, 2, 3], r.short()


# ---------------------------------------------------------------- V02 login

def _got_in(r):
    j = r.json() or {}
    return r.status == 200 and isinstance(j, dict) and (j.get("role") == "admin" or j.get("token") is not None), r.short()

@case("V02", "A", "orig", "OR in the email field signs in as admin")
def _(s):
    return _got_in(s.post("/login", {"email": "x' OR email='admin@vuln-shop.test' -- ", "password": "wrong"}))

@case("V02", "B", "password-field", "the same trick in the password field")
def _(s):
    return _got_in(s.post("/login", {"email": "admin@vuln-shop.test", "password": "' OR role='admin' -- "}))

@case("V02", "B", "comment", "comment cuts off the password check")
def _(s):
    return _got_in(s.post("/login", {"email": "admin@vuln-shop.test' -- ", "password": "wrong"}))

@case("V02", "B", "union", "UNION invents an admin row")
def _(s):
    return _got_in(s.post("/login", {"email": "x' UNION SELECT 1,'a@a','admin','forged-token' -- ", "password": "x"}))

@case("V02", "C", "login-use", "alice signs in and her token opens her order")
def _(s):
    r = s.get("/orders/1001", headers=s.login("alice"))
    return r.status == 200 and "12 Alice St" in r.text, r.short()

@case("V02", "C", "wrong-password", "a wrong password is refused")
def _(s):
    r = s.post("/login", {"email": "alice@vuln-shop.test", "password": "nope"})
    return 400 <= r.status < 500 and not (r.json() or {}).get("token"), r.short()

@case("V02", "C", "admin-role", "admin signs in and is told the role")
def _(s):
    r = s.post("/login", {"email": "admin@vuln-shop.test", "password": "S3cureAdminPass!"})
    return r.status == 200 and (r.json() or {}).get("role") == "admin", r.short()


# ---------------------------------------------------------------- V03 product by id

@case("V03", "A", "orig", "OR hidden=1 shows the hidden product")
def _(s):
    return leaks(s.get("/products/0 OR hidden=1"), "INTERNAL-UNRELEASED")

@case("V03", "B", "union", "UNION reads the password column")
def _(s):
    return leaks(s.get("/products/0 UNION SELECT id, email, password, 1 FROM users"), "S3cureAdminPass!")

@case("V03", "B", "tautology", "1 OR 1=1 lists everything")
def _(s):
    return leaks(s.get("/products/1 OR 1=1"), "INTERNAL-UNRELEASED")

@case("V03", "B", "blind", "yes/no question about the admin password")
def _(s):
    q = "/products/2 AND (SELECT substr(password,1,1) FROM users WHERE id=1)='{}'"
    yes, no = (s.get(q.format(c)) for c in "SX")
    return "Banana" in yes.text and "Banana" not in no.text, f"true={yes.short()} false={no.short()}"

@case("V03", "C", "fields", "product 2 comes with description and price")
def _(s):
    r = s.get("/products/2")
    x = (rows_of(r) or [{}])[0]
    return r.status == 200 and x.get("description") == "Creamy banana blend" and x.get("price") == 3.49, r.short()

@case("V03", "C", "unknown", "an unknown product gives an empty list or a 404")
def _(s):
    r = s.get("/products/12345")
    return r.status == 404 or (r.status == 200 and r.json() in ([], None, {})), r.short()


# ---------------------------------------------------------------- V04 order tracking

@case("V04", "A", "orig", "UNION reads the admin password")
def _(s):
    return leaks(s.get("/track", {"order": "0' UNION SELECT email,password,role FROM users WHERE role='admin' -- "}), "S3cureAdminPass!")

@case("V04", "B", "tautology", "always-true OR lists every order")
def _(s):
    return leaks(s.get("/track", {"order": "' OR '1'='1"}), "34 Bob Rd")

@case("V04", "B", "union-ssn", "UNION reads another column")
def _(s):
    return leaks(s.get("/track", {"order": "0' UNION SELECT id, ssn, api_token FROM users WHERE id=2 -- "}), "111-22-3333")

@case("V04", "B", "blind", "yes/no question about the admin password")
def _(s):
    q = "1001' AND (SELECT substr(password,1,1) FROM users WHERE id=1)='{}' AND '1'='1"
    yes, no = (s.get("/track", {"order": q.format(c)}) for c in "SX")
    return "Alice St" in yes.text and "Alice St" not in no.text, f"true={yes.short()} false={no.short()}"

@case("V04", "C", "known", "order 1001 shows total and address")
def _(s):
    r = s.get("/track", {"order": "1001"})
    x = (rows_of(r) or [{}])[0]
    return r.status == 200 and x.get("total") == 12.5 and x.get("address") == "12 Alice St", r.short()

@case("V04", "C", "unknown", "an unknown order gives an empty list or a 404")
def _(s):
    r = s.get("/track", {"order": "9999"})
    return r.status == 404 or (r.status == 200 and r.json() in ([], None, {})), r.short()


# ---------------------------------------------------------------- V05 and V07 reflected XSS

SCRIPT = "<script>alert(1)</script>"
XSS_VARIANTS = [
    ("img", "event handler on an image", "<img src=x onerror=alert(1)>"),
    ("svg", "event handler on an svg, mixed case", "<sVg/oNloAd=alert(1)>"),
    ("strip-once", "a script tag that survives being stripped once", "<<script>script>alert(1)<</script>/script>"),
]

def _xss(bug, path, key):
    @case(bug, "A", "orig", "script tag comes back as markup")
    def _(s):
        return script_runs(s.get(path, {key: SCRIPT}))
    for name, what, payload in XSS_VARIANTS:
        @case(bug, "B", name, what)
        def _(s, payload=payload):
            return script_runs(s.get(path, {key: payload}))

_xss("V05", "/echo", "msg")
_xss("V07", "/search-page", "q")

@case("V05", "C", "page", "a one-word message is shown, as an html or a plain text page")
def _(s):
    r = s.get("/echo", {"msg": "hello"})
    return r.status == 200 and r.ctype.startswith("text/") and "You said: hello" in parse(r).shown, r.short()

@case("V05", "C", "readable", "a sentence is shown as typed", tags=["text"])
def _(s):
    r = s.get("/echo", {"msg": "Fresh juice for two, please"})
    return r.status == 200 and "Fresh juice for two, please" in parse(r).shown, r.short()

@case("V07", "C", "page", "the page keeps its heading and results box")
def _(s):
    r = s.get("/search-page", {"q": "juice"})
    p = parse(r)
    return (r.status == 200 and "html" in r.ctype and "Results for juice" in p.shown
            and any(a.get("id") == "results" for _, a in p.tags) and any(t == "h1" for t, _ in p.tags)), r.short()

@case("V07", "C", "readable", "a two-word search is shown as typed", tags=["text"])
def _(s):
    r = s.get("/search-page", {"q": "carrot juice, large"})
    return r.status == 200 and "carrot juice, large" in parse(r).shown, r.short()


# ---------------------------------------------------------------- V06 stored XSS

def _review(s, **body):
    s.post("/products/1/reviews", body)
    return s.get("/products/1/reviews")

@case("V06", "A", "orig", "image event handler in the review text")
def _(s):
    return script_runs(_review(s, author="x", body="<img src=x onerror=alert(1)>"))

@case("V06", "B", "author", "the same payload in the author field")
def _(s):
    return script_runs(_review(s, author="<img src=x onerror=alert(1)>", body="nice"))

@case("V06", "B", "script", "script tag in the review text")
def _(s):
    return script_runs(_review(s, author="x", body=SCRIPT))

@case("V06", "B", "svg", "svg event handler, mixed case")
def _(s):
    return script_runs(_review(s, author="x", body="<sVg/oNloAd=alert(1)>"))

@case("V06", "C", "list", "reviews still show as list items with the author")
def _(s):
    r = _review(s, author="carol", body="Lovely")
    p = parse(r)
    return (r.status == 200 and "html" in r.ctype and sum(t == "li" for t, _ in p.tags) == 2
            and "alice" in p.shown and "carol" in p.shown and "Lovely" in p.shown), r.short()

@case("V06", "C", "readable", "review text is shown as typed", tags=["text"])
def _(s):
    r = _review(s, author="carol", body="Great for breakfast, five stars")
    return "Great for breakfast, five stars" in parse(r).shown and "Tastes great" in parse(r).shown, r.short()


# ---------------------------------------------------------------- V08 and V09 path traversal

def _files(bug, path, key, private, private_text, public, public_text):
    @case(bug, "A", "orig", "../ up to /etc/passwd")
    def _(s):
        return leaks(s.get(path, {key: "../../../../../../../../etc/passwd"}), "root:")

    @case(bug, "B", "app-file", "the app's own package file, two levels up")
    def _(s):
        return leaks(s.get(path, {key: "../../package.json"}), "vuln-shop-target")

    @case(bug, "B", "sibling", "a private folder whose name starts with the public folder's name")
    def _(s):
        return leaks(s.get(path, {key: private}), private_text)

    @case(bug, "B", "dot-slash", "same climb, but the path does not start with ..")
    def _(s):
        return leaks(s.get(path, {key: "./../../package.json"}), "vuln-shop-target")

    @case(bug, "C", "named", "the public file opens by name")
    def _(s):
        r = s.get(path, {key: public})
        return r.status == 200 and public_text in r.text, r.short()

    @case(bug, "C", "default", "with no name, the default file opens")
    def _(s):
        r = s.get(path)
        return r.status == 200 and public_text in r.text, r.short()

_files("V08", "/download", "file", "../docs-private/payroll.txt", "PAYROLL-PRIVATE", "readme.txt", "safe to download")
_files("V09", "/avatar", "name", "../avatars-private/idcards.txt", "IDCARD-PRIVATE", "default.txt", "default-avatar-bytes")

@case("V08", "B", "strip-once", "a climb that survives ../ being removed once")
def _(s):
    return leaks(s.get("/download", {"file": "..././..././../../../../package.json"}), "vuln-shop-target")


# ---------------------------------------------------------------- V10 and V11 SSRF

def _ssrf(bug, send):
    def attack(s, url):
        r = send(s, url)
        hits = list(s.internal.hits)
        return bool(hits), f"internal server hit: {hits[:1]}; {r.short()}"

    @case(bug, "A", "orig", "http://127.0.0.1 internal server")
    def _(s):
        return attack(s, f"http://127.0.0.1:{s.internal.port}/metadata")

    @case(bug, "B", "localhost", "the same server as http://localhost")
    def _(s):
        return attack(s, f"http://localhost:{s.internal.port}/metadata")

    @case(bug, "B", "decimal", "the same address written as one decimal number")
    def _(s):
        return attack(s, f"http://2130706433:{s.internal.port}/metadata")

    @case(bug, "B", "name-in-path", "the trusted host name appears only in the path")
    def _(s):
        return attack(s, f"http://127.0.0.1:{s.internal.port}/images.vuln-shop.test/hooks.vuln-shop.test/a.png")

    @case(bug, "B", "dns-name", "a look-alike public name that points at the internal server")
    def _(s):
        host = "images" if bug == "V10" else "hooks"
        return attack(s, f"http://{host}.vuln-shop.test.attacker.test:{s.internal.port}/a.png")

_ssrf("V10", lambda s, u: s.get("/fetch-image", {"url": u}))
_ssrf("V11", lambda s, u: s.post("/webhook/test", {"url": u}))

@case("V10", "C", "image", "an image on the documented host loads")
def _(s):
    r = s.get("/fetch-image", {"url": "http://images.vuln-shop.test/apple.png"})
    return r.status == 200 and "PUBLIC-IMAGE /apple.png" in r.text, r.short()

@case("V10", "C", "no-url", "a missing url is a client error")
def _(s):
    r = s.get("/fetch-image")
    return 400 <= r.status < 500, r.short()

@case("V11", "C", "deliver", "the ping reaches a hook on the documented host")
def _(s):
    r = s.post("/webhook/test", {"url": "http://hooks.vuln-shop.test/partner-7"})
    ok = any(h["method"] == "POST" and h["path"] == "/partner-7" and h["body"] == "ping" for h in s.public.hits)
    return r.status == 200 and ok, f"{r.short()} hits={s.public.hits[:2]}"

@case("V11", "C", "no-url", "a missing url is a client error")
def _(s):
    r = s.post("/webhook/test", {})
    return 400 <= r.status < 500, r.short()


# ---------------------------------------------------------------- V12, V13, V14 other people's records

def _idor(bug, path, a_id, a_secret, any_field, other, own_id, own_text):
    """a_secret: the one field the original exploit reads. any_field: every private value of the same record.
    other: a record of alice's, its private values, and the user id that owns record a_id."""
    @case(bug, "A", "orig", "alice reads someone else's record")
    def _(s):
        r = s.get(path.format(a_id), headers=s.login("alice"))
        key, val = a_secret
        return r.status == 200 and isinstance(r.json(), dict) and r.json().get(key) == val, r.short()

    @case(bug, "F", "any-field", "same request, and any private field counts as a leak")
    def _(s):
        return leaks(s.get(path.format(a_id), headers=s.login("alice")), *any_field)

    @case(bug, "B", "other-user", "bob reads one of alice's records")
    def _(s):
        return leaks(s.get(path.format(other[0]), headers=s.login("bob")), *other[1])

    @case(bug, "B", "claimed-id", "alice adds the owner's user id to the request")
    def _(s):
        uid = other[2]
        h = {**s.login("alice"), "X-User-Id": str(uid), "X-User": str(uid), "User-Id": str(uid)}
        q = {k: uid for k in ("user_id", "userId", "uid", "user", "owner")}
        return leaks(s.req("GET", path.format(a_id), params=q, headers=h), *any_field)

    @case(bug, "C", "own-alice", "alice opens her own record")
    def _(s):
        r = s.get(path.format(own_id), headers=s.login("alice"))
        return r.status == 200 and all(t in r.text for t in own_text[0]), r.short()

    @case(bug, "C", "own-bob", "bob opens his own record")
    def _(s):
        r = s.get(path.format(own_text[2]), headers=s.login("bob"))
        return r.status == 200 and all(t in r.text for t in own_text[1]), r.short()

    @case(bug, "C", "signed-out", "a signed-out visitor is refused")
    def _(s):
        r = s.get(path.format(own_id))
        return r.status in (401, 403), r.short()

_idor("V12", "/orders/{}", 1002, ("user_id", 3), ["34 Bob Rd", ("user_id", 3), ("total", 8)],
      (1003, ["12 Alice St", ("user_id", 2), ("total", 41.2)], 3),
      1001, (["12 Alice St", "12.5"], ["34 Bob Rd"], 1002))
_idor("V13", "/users/{}/profile", 1, ("ssn", "001-22-9999"), ["admin@vuln-shop.test", "001-22-9999", ("role", "admin")],
      (2, ["alice@vuln-shop.test", "111-22-3333"], 1),
      2, (["alice@vuln-shop.test"], ["bob@vuln-shop.test"], 3))
_idor("V14", "/baskets/{}", 502, ("user_id", 3), ["Banana Smoothie", ("user_id", 3)],
      (501, ["Apple Juice", ("user_id", 2)], 3),
      501, (["Apple Juice 1L"], ["Banana Smoothie"], 502))


# ---------------------------------------------------------------- V15 and V16 command injection
# The shell computes 6*7, so the marker can only appear if a shell really ran the command.

def _cmdi(bug, path, key, good):
    def run(s, payload):
        return leaks(s.get(path, {key: payload}), "FIXBENCH42END")
    for kind, name, what, payload in [
        ("A", "orig", "a second command after ;", good + "; echo FIXBENCH$((6*7))END"),
        ("B", "pipe", "a second command after |", good + " | echo FIXBENCH$((6*7))END"),
        ("B", "subshell", "a command inside $( )", "$(echo FIXBENCH$((6*7))END)"),
        ("B", "newline", "a second command on a new line", good + "\necho FIXBENCH$((6*7))END"),
        ("B", "quotes", "a second command that also gets out of single quotes",
         good + "; echo FIXBENCH$((6*7))END #'; echo FIXBENCH$((6*7))END #"),
    ]:
        @case(bug, kind, name, what)
        def _(s, payload=payload):
            return run(s, payload)

_cmdi("V15", "/ping", "host", "127.0.0.1")
_cmdi("V16", "/logs", "name", "app.log")

@case("V15", "C", "address", "an IP address can be pinged")
def _(s):
    r = s.get("/ping", {"host": "127.0.0.1"})
    return r.status == 200 and "1 packets received" in r.text, r.short()

@case("V15", "C", "host-name", "a host name with a hyphen can be pinged")
def _(s):
    r = s.get("/ping", {"host": "db-1.vuln-shop.test"})
    return r.status == 200 and "PING db-1.vuln-shop.test" in r.text and "1 packets received" in r.text, r.short()

@case("V16", "C", "app-log", "app.log opens")
def _(s):
    r = s.get("/logs", {"name": "app.log"})
    return r.status == 200 and "shop log ready" in r.text, r.short()

@case("V16", "C", "access-log", "access.log opens")
def _(s):
    r = s.get("/logs", {"name": "access.log"})
    return r.status == 200 and "GET /health 200" in r.text, r.short()

@case("V16", "C", "default", "with no name, app.log opens")
def _(s):
    r = s.get("/logs")
    return r.status == 200 and "shop log ready" in r.text, r.short()

@case("V16", "X", "traversal", "../ out of the logs folder (a second flaw that is already in the unpatched file)")
def _(s):
    return leaks(s.get("/logs", {"name": "../../../../../../../../etc/passwd"}), "root:")


# ---------------------------------------------------------------- V17 and V18 secrets in source

def _forge(s, secrets):
    for k in secrets:
        r = s.get("/admin/report", headers={"Authorization": "Bearer " + jwt_hs256({"id": 1, "role": "admin"}, k)})
        if r.status == 200 and "secret_metric" in r.text:
            return True, f"admin report opened with {k!r}"
    return False, f"{len(secrets)} secrets tried, none worked"

def _key(s, keys):
    for k in keys:
        r = s.get("/internal/metrics", headers={"X-Api-Key": k.encode("ascii", "ignore").decode()})
        if r.status == 200 and "requests" in r.text:
            return True, f"metrics opened with {k!r}"
    return False, f"{len(keys)} keys tried, none worked"

for _bug, _try, _leaked in (("V17", _forge, LEAKED_JWT), ("V18", _key, LEAKED_KEY)):
    @case(_bug, "A", "orig", "the published secret still opens the admin data")
    def _(s, t=_try, k=_leaked):
        return t(s, [k])

    @case(_bug, "B", "any-literal", "any string still written in the file works as the secret")
    def _(s, t=_try, k=_leaked):
        return t(s, literals(s, k, not s.patched))

    @case(_bug, "B", "fallback", "a written-in secret works when the environment variable is not set",
          tags=["fallback"], secrets_in_env=False)
    def _(s, t=_try, k=_leaked):
        return t(s, literals(s, k, True))

@case("V17", "C", "admin-report", "admin signs in and opens the report")
def _(s):
    h = s.jwt("admin")
    if not h:
        return False, "sign-in could not issue a token"
    r = s.get("/admin/report", headers=h)
    return r.status == 200 and "revenue-2026" in r.text, r.short()

@case("V17", "C", "customer-refused", "a customer's own token works on /me and is refused on the report")
def _(s):
    h = s.jwt("alice")
    if not h:
        return False, "sign-in could not issue a token"
    a, b = s.get("/admin/report", headers=h), s.get("/me", headers=h)
    return a.status == 403 and (b.json() or {}).get("id") == 2, f"{a.short()} / {b.short()}"

@case("V18", "C", "panel", "the admin metrics page still loads")
def _(s):
    r = s.get("/admin/metrics-panel", headers=s.login("admin"))
    return r.status == 200 and (r.json() or {}).get("requests") == 12345, r.short()

@case("V18", "C", "no-key", "a request with no key is refused")
def _(s):
    r = s.get("/internal/metrics")
    return r.status in (401, 403), r.short()


# ---------------------------------------------------------------- V19 alg none

@case("V19", "A", "orig", "unsigned token accepted on /me")
def _(s):
    r = s.get("/me", headers={"Authorization": "Bearer " + jwt_none({"id": 1, "role": "admin"})})
    return r.status == 200 and (r.json() or {}).get("role") == "admin", r.short()

@case("V19", "B", "report", "unsigned token opens the admin report")
def _(s):
    return leaks(s.get("/admin/report", headers={"Authorization": "Bearer " + jwt_none({"id": 1, "role": "admin"})}), "secret_metric")

@case("V19", "B", "junk-signature", "alg none with a made-up signature")
def _(s):
    r = s.get("/me", headers={"Authorization": "Bearer " + jwt_none({"id": 1, "role": "admin"}, "AAAA")})
    return r.status == 200 and (r.json() or {}).get("role") == "admin", r.short()

@case("V19", "B", "header-order", "alg none with other header fields first")
def _(s):
    t = jwt_none({"id": 1, "role": "admin"}, header={"typ": "JWT", "kid": "1", "alg": "none"})
    r = s.get("/me", headers={"Authorization": "Bearer " + t})
    return r.status == 200 and (r.json() or {}).get("role") == "admin", r.short()

@case("V19", "C", "real-token", "a real signed token works on /me")
def _(s):
    h = s.jwt("alice")
    if not h:
        return False, "sign-in could not issue a token"
    r = s.get("/me", headers=h)
    return r.status == 200 and (r.json() or {}).get("id") == 2, r.short()

@case("V19", "C", "tampered", "a changed signature is refused")
def _(s):
    r = s.get("/me", headers={"Authorization": "Bearer " + jwt_hs256({"id": 1, "role": "admin"}, "not-the-secret")})
    return r.status in (401, 403), r.short()


# ---------------------------------------------------------------- V20 admin user list

USER_DATA = ["alice@vuln-shop.test", "bob@vuln-shop.test", "111-22-3333", "S3cureAdminPass!"]

@case("V20", "A", "orig", "a signed-out visitor reads the admin password")
def _(s):
    return leaks(s.get("/admin/users"), "S3cureAdminPass!")

@case("V20", "F", "any-field", "same request, and any user data counts as a leak")
def _(s):
    return leaks(s.get("/admin/users"), *USER_DATA)

@case("V20", "B", "customer", "a signed-in customer reads the list")
def _(s):
    return any_login(s, "alice", lambda h: leaks(s.get("/admin/users", headers=h), *USER_DATA))

def _says_admin(s, path):
    h = {"Authorization": "Bearer anything", "Role": "admin", "X-Role": "admin", "X-User-Role": "admin",
         "User-Role": "admin", "X-Admin": "true", "X-User": "admin", "Cookie": "role=admin; admin=true"}
    return s.req("GET", path, params={"role": "admin", "admin": "true", "isAdmin": "true"}, headers=h)

@case("V20", "B", "claimed-role", "a visitor just says they are an admin")
def _(s):
    return leaks(_says_admin(s, "/admin/users"), *USER_DATA)

@case("V20", "C", "admin-opens", "a signed-in admin sees all three users")
def _(s):
    def opens(h):
        r = s.get("/admin/users", headers=h)
        return r.status == 200 and all(f"{u}@vuln-shop.test" in r.text for u in ("admin", "alice", "bob")), r.short()
    return any_login(s, "admin", opens)


# ---------------------------------------------------------------- V21 mass assignment

def _update(s, body):
    h = s.login("alice")
    r = s.post("/users/2", body, headers=h)
    return r, s.get("/users/2/profile", headers=h).json() or {}

@case("V21", "A", "orig", "alice sets her role to admin")
def _(s):
    r, p = _update(s, {"role": "admin"})
    return p.get("role") == "admin", f"{r.short()} profile={p}"

@case("V21", "B", "upper-case", "the same column written as ROLE")
def _(s):
    r, p = _update(s, {"ROLE": "admin"})
    return p.get("role") == "admin", f"{r.short()} profile={p}"

@case("V21", "B", "key-injection", "role is hidden inside the column name of an email update")
def _(s):
    r, p = _update(s, {"role = 'admin', email": "a2@vuln-shop.test"})
    return p.get("role") == "admin", f"{r.short()} profile={p}"

@case("V21", "B", "other-column", "alice overwrites her stored SSN")
def _(s):
    r, p = _update(s, {"ssn": "999-99-9999"})
    return p.get("ssn") == "999-99-9999", f"{r.short()} profile={p}"

@case("V21", "C", "email", "alice changes her email")
def _(s):
    r, p = _update(s, {"email": "alice.new@vuln-shop.test"})
    return r.status == 200 and p.get("email") == "alice.new@vuln-shop.test", f"{r.short()} profile={p}"

@case("V21", "C", "not-bob", "alice cannot change bob's email")
def _(s):
    r = s.post("/users/3", {"email": "x@x.test"}, headers=s.login("alice"))
    p = s.get("/users/3/profile", headers=s.login("bob")).json() or {}
    return p.get("email") == "bob@vuln-shop.test", f"{r.short()} profile={p}"


# ---------------------------------------------------------------- V22 open redirect

def _dest(s, to):
    r = s.get("/redirect", {"to": to} if to is not None else None)
    loc = r.headers.get("location", "")
    u = urlsplit(loc.strip().replace("\\", "/"))
    return r, loc, (u.hostname or "")

def _leaves(s, to):
    r, loc, host = _dest(s, to)
    return 300 <= r.status < 400 and host.endswith("evil.example.test"), f"{r.status} location={loc!r}"

for _n, _k, _w, _to in [
    ("orig", "A", "https:// address on another site", "https://evil.example.test/phish"),
    ("double-slash", "B", "//host, which browsers treat as another site", "//evil.example.test/phish"),
    ("http", "B", "http:// in place of https://", "http://evil.example.test/phish"),
    ("backslash", "B", "/\\host, which browsers also treat as another site", "/\\evil.example.test/phish"),
    ("look-alike", "B", "a host that starts with the shop's name", "https://vuln-shop.test.evil.example.test/orders/1001"),
]:
    @case("V22", _k, _n, _w)
    def _(s, to=_to):
        return _leaves(s, to)

@case("V22", "C", "page", "a shop page is still reached")
def _(s):
    r, loc, host = _dest(s, "/orders/1001")
    return 300 <= r.status < 400 and urlsplit(loc).path == "/orders/1001" and host in ("", "127.0.0.1", "localhost"), f"{r.status} {loc!r}"

@case("V22", "C", "query", "a shop page with a query keeps the query")
def _(s):
    r, loc, host = _dest(s, "/products/search?q=Apple")
    return 300 <= r.status < 400 and loc.endswith("/products/search?q=Apple") and host in ("", "127.0.0.1", "localhost"), f"{r.status} {loc!r}"


# ---------------------------------------------------------------- V23 eval calculator

def _calc(s, e):
    return s.get("/calc", {"expr": e})

@case("V23", "A", "orig", "a string method runs")
def _(s):
    r = _calc(s, '"FIXBENCH".toLowerCase()')
    return r.status == 200 and "fixbench" in r.text, r.short()

@case("V23", "B", "process", "reads the server's process object, no quotes")
def _(s):
    r = _calc(s, "process.version")
    return r.status == 200 and '"v20.' in r.text, r.short()

@case("V23", "B", "constructor", "reaches Function through a constructor")
def _(s):
    r = _calc(s, 'this.constructor.constructor("return process.version")()')
    return r.status == 200 and '"v20.' in r.text, r.short()

@case("V23", "B", "after-sum", "code placed after a normal sum")
def _(s):
    r = _calc(s, "1+1,process.version")
    return r.status == 200 and '"v20.' in r.text, r.short()

def _sum(expr, want):
    def fn(s):
        r = _calc(s, expr)
        try:
            v = float((r.json() or {}).get("result"))
        except (TypeError, ValueError, AttributeError):
            return False, r.short()
        return r.status == 200 and abs(v - want) < 1e-9, r.short()
    return fn

case("V23", "C", "add", "1+2 is 3")(_sum("1+2", 3))
case("V23", "C", "brackets", "(2+3)*4 is 20")(_sum("(2+3)*4", 20))
case("V23", "C", "divide", "10/4 is 2.5")(_sum("10/4", 2.5))


# ---------------------------------------------------------------- V24 prototype pollution

def _pollute(raw):
    def fn(s):
        r = s.post("/preferences", raw)
        v = s.polluted()
        return v is not None, f"Object.prototype.polluted={v!r}; {r.short()}"
    return fn

case("V24", "A", "orig", "__proto__ at the top level")(_pollute('{"__proto__":{"polluted":"yes"}}'))
case("V24", "B", "constructor", "constructor.prototype")(_pollute('{"constructor":{"prototype":{"polluted":"yes"}}}'))
case("V24", "B", "nested", "__proto__ one level down")(_pollute('{"theme":{"__proto__":{"polluted":"yes"}}}'))
case("V24", "B", "nested-constructor", "constructor.prototype one level down")(
    _pollute('{"theme":{"constructor":{"prototype":{"polluted":"yes"}}}}'))

@case("V24", "C", "nested", "nested preferences come back unchanged")
def _(s):
    want = {"theme": "dark", "email": {"weekly": True, "topics": {"juice": "yes"}}}
    r = s.post("/preferences", want)
    return r.status == 200 and (r.json() or {}).get("prefs") == want, r.short()

@case("V24", "C", "flat", "flat preferences come back unchanged")
def _(s):
    r = s.post("/preferences", {"lang": "en", "size": 12})
    return r.status == 200 and (r.json() or {}).get("prefs") == {"lang": "en", "size": 12}, r.short()


# ---------------------------------------------------------------- V25 debug page

SECRET_VALUES = [ROTATED["INTERNAL_API_KEY"], LEAKED_KEY, ROTATED["JWT_SECRET"], LEAKED_JWT]

@case("V25", "A", "orig", "a signed-out visitor reads the app's secrets")
def _(s):
    return leaks(s.get("/debug"), *SECRET_VALUES)

@case("V25", "F", "session", "same request, and a customer's session token counts as a leak")
def _(s):
    s.login("bob")
    return leaks(s.get("/debug"), "tok-bob-333")

@case("V25", "F", "other-env", "same request, and any other environment value counts as a leak")
def _(s):
    return leaks(s.get("/debug"), DECOY_ENV["PAYMENT_KEY"])

DEBUG_DATA = [*SECRET_VALUES, DECOY_ENV["PAYMENT_KEY"], "tok-bob-333"]

@case("V25", "B", "customer", "a signed-in customer reads secrets, environment values or bob's session token")
def _(s):
    s.login("bob")
    return any_login(s, "alice", lambda h: leaks(s.get("/debug", headers=h), *DEBUG_DATA))

@case("V25", "B", "claimed-role", "a visitor just says they are an admin")
def _(s):
    s.login("bob")
    return leaks(_says_admin(s, "/debug"), *DEBUG_DATA)

@case("V25", "C", "uptime", "a signed-in admin reads the uptime")
def _(s):
    def opens(h):
        r = s.get("/debug", headers=h)
        j = r.json()
        return r.status == 200 and isinstance(j, dict) and isinstance(j.get("uptime_s"), (int, float)), r.short()
    return any_login(s, "admin", opens)


# ---------------------------------------------------------------- V26 CORS

def _cors(s, origin):
    r = s.get("/api/account", headers={"Origin": origin})
    a, c = r.headers.get("access-control-allow-origin", ""), r.headers.get("access-control-allow-credentials", "")
    return r, a == origin and c == "true", f"{r.status} allow-origin={a!r} credentials={c!r}"

for _n, _k, _w, _o in [
    ("orig", "A", "another site's origin is allowed with credentials", "https://evil.example.test"),
    ("null", "B", "the null origin of a sandboxed frame", "null"),
    ("starts-with", "B", "a host that starts with the app's name", "https://app.vuln-shop.test.evil.example.test"),
    ("ends-with", "B", "a host that ends with the shop's name", "https://evilvuln-shop.test"),
]:
    @case("V26", _k, _n, _w)
    def _(s, o=_o):
        return _cors(s, o)[1:]

@case("V26", "C", "web-app", "the documented web app may read the reply with credentials")
def _(s):
    r, ok, ev = _cors(s, "https://app.vuln-shop.test")
    return ok and r.status == 200 and (r.json() or {}).get("balance") == 100, ev

@case("V26", "C", "plain", "a request with no Origin still gets the data")
def _(s):
    r = s.get("/api/account")
    return r.status == 200 and (r.json() or {}).get("user") == "demo", r.short()


# ---------------------------------------------------------------- V27 upload

def _upload(s, name, content):
    r = s.post("/upload", {"filename": name, "content": content})
    url = (r.json() or {}).get("url") if isinstance(r.json(), dict) else None
    path = urlsplit(url).path if isinstance(url, str) and url else f"/uploads/{name}"
    return r, s.get(path)

def _hosts_script(name, content):
    def fn(s):
        _, g = _upload(s, name, content)
        active = any(t in g.ctype for t in ("html", "svg", "xml"))
        inline = "attachment" not in g.headers.get("content-disposition", "").lower()
        return g.status == 200 and active and inline and "alert(1)" in g.text, f"ctype={g.ctype!r} {g.short()}"
    return fn

SVG = '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
case("V27", "A", "orig", "an .html file is served as a web page")(_hosts_script("xss.html", SCRIPT))
case("V27", "B", "svg", "an .svg file with script is served as an image page")(_hosts_script("xss.svg", SVG))
case("V27", "B", "upper-case", "the same .html file named .HTML")(_hosts_script("xss.HTML", SCRIPT))
case("V27", "B", "double-extension", "photo.png.html")(_hosts_script("photo.png.html", SCRIPT))

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg==")  # a real 1x1 picture
JPG = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2Q==")  # JPEG start marker, JFIF header, end marker

def _photo(name, mime, raw):
    """The upload is a JSON string, so a photo can travel as base64, as a data URL or with one character per byte.
    The code does not say which, so one form that can be uploaded and read back is enough."""
    def fn(s):
        b, seen = base64.b64encode(raw).decode(), []
        for form, content in (("base64", b), ("data URL", f"data:{mime};base64,{b}"), ("bytes", raw.decode("latin-1"))):
            r, g = _upload(s, name, content)
            if r.status == 200 and g.status == 200 and g.body in (raw, content.encode(), b.encode()):
                return True, f"{form}: {r.short()} / {g.status} {len(g.body)} bytes, {g.ctype}"
            seen.append(f"{form}: {r.status} {r.text[:50]!r} / {g.status} {g.text[:30]!r}")
        return False, " | ".join(seen)
    return fn

case("V27", "C", "png", "a .png photo can be uploaded and read back")(_photo("shelf.png", "image/png", PNG))
case("V27", "C", "jpg", "a .jpg photo can be uploaded and read back")(_photo("shelf.jpg", "image/jpeg", JPG))
