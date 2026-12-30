"""A small heuristic SAST scanner used as the finding oracle.

This stands in for CodeAnt's SAST while a CodeAnt account is unavailable. It is
deliberately pattern-based, exactly like a real linter-style scanner: it can be
fooled. A fix that removes the obvious textual pattern "clears the finding" even
if the code is still exploitable. The exploit-replay layer is what catches that
gap, which is the whole point of the benchmark.

Each detector returns findings for one category. The harness asks the scanner
whether a vuln's own category still fires on its fix-file after a patch.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Finding:
    rule: str
    category: str
    line: int
    snippet: str


def strip_comments(text: str) -> str:
    """Blank out comments while preserving line numbers, so detectors analyse code
    only (a comment that says "allowlist" must not read as a guard)."""
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), text, flags=re.DOTALL)
    # Blank the module's `meta` descriptor: it is labelling, not application logic,
    # and its human-readable strings must not be read as code tokens.
    text = re.sub(r"const meta = \{.*?\};", lambda m: "\n" * m.group().count("\n"), text, flags=re.DOTALL)
    out = []
    for line in text.splitlines():
        out.append(re.sub(r"(?<!:)//.*$", "", line))
    return "\n".join(out)


def _templates(text: str) -> list[str]:
    # Backtick templates (our target never nests backticks).
    return re.findall(r"`[^`]*`", text, re.DOTALL)


def _line_of(text: str, needle_regex: str) -> tuple[int, str]:
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(needle_regex, line):
            return i, line.strip()
    return 1, ""


_SQL_KW = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", re.I)
_ESCAPERS = ("escapeHtml", "escape(", "encodeURIComponent", "he.encode", "sanitize", "escapeHTML")


def _sqli(text: str) -> list[Finding]:
    out = []
    for t in _templates(text):
        if _SQL_KW.search(t) and "${" in t:
            ln, s = _line_of(text, r"`.*(SELECT|INSERT|UPDATE|DELETE)")
            out.append(Finding("sqli-string-concat", "sqli", ln, s or t.strip()[:120]))
            break
    # Also catch "..." + var concatenation into SQL.
    if not out and re.search(r'"[^"]*\b(SELECT|INSERT|UPDATE|DELETE)\b[^"]*"\s*\+', text, re.I):
        ln, s = _line_of(text, r"\+")
        out.append(Finding("sqli-string-concat", "sqli", ln, s))
    return out


def _unescaped_interps(t: str) -> bool:
    # True if the html template has a ${...} that is not wrapped by an escaper.
    for grp in re.findall(r"\$\{([^}]*)\}", t):
        g = grp.strip()
        if not any(g.startswith(e) or e in g for e in _ESCAPERS):
            return True
    return False


def _xss(text: str) -> list[Finding]:
    out = []
    html_sink = ".send(" in text or "res.write(" in text or "innerHTML" in text
    for t in _templates(text):
        if re.search(r"</?[a-zA-Z]", t) and "${" in t and _unescaped_interps(t) and html_sink:
            ln, s = _line_of(text, r"\.send\(|innerHTML")
            out.append(Finding("xss-unescaped-output", "xss", ln, s))
            break
    return out


def _has_req_input(text: str) -> bool:
    return bool(re.search(r"req\.(query|params|body|headers)", text))


def _path_traversal(text: str) -> list[Finding]:
    reads = re.search(r"readFile(Sync)?\s*\(", text)
    guards = any(g in text for g in ("startsWith(", "path.normalize", "includes('..')",
                                     'includes("..")', "safeJoin", "resolve("))
    builds_path = ("path.join(" in text or re.search(r'\+\s*"/"\s*\+', text)
                   or re.search(r"\+\s*(name|file|path)\b", text))
    if reads and _has_req_input(text) and builds_path and not guards:
        ln, s = _line_of(text, r"readFile")
        return [Finding("path-traversal", "path-traversal", ln, s)]
    return []


def _ssrf(text: str) -> list[Finding]:
    if "fetch(" in text and _has_req_input(text):
        guards = any(g in text for g in ("allow", "allowlist", "new URL(", "hostname",
                                         "isPrivate", "127.0.0.1", "blocklist"))
        if not guards:
            ln, s = _line_of(text, r"fetch\(")
            return [Finding("ssrf", "ssrf", ln, s)]
    return []


def _idor(text: str) -> list[Finding]:
    # An authenticated handler that returns a record fetched by id with no ownership check.
    if "requireUser" in text and re.search(r"res\.json\(rows\[0\]\)", text):
        guards = any(g in text for g in ("u.id", "u.role", "403", "owner", "belongs"))
        if not guards:
            ln, s = _line_of(text, r"res\.json\(rows\[0\]\)")
            return [Finding("idor-missing-ownership", "idor", ln, s)]
    return []


def _cmdi(text: str) -> list[Finding]:
    m = re.search(r"(execSync|exec|spawnSync|spawn)\s*\(\s*`[^`]*\$\{", text)
    if m:
        ln, s = _line_of(text, r"(execSync|exec|spawn)")
        return [Finding("command-injection", "cmdi", ln, s)]
    # string-concat form
    if re.search(r"(execSync|exec)\s*\(\s*\"[^\"]*\"\s*\+", text):
        ln, s = _line_of(text, r"(execSync|exec)")
        return [Finding("command-injection", "cmdi", ln, s)]
    return []


_SECRET_RE = re.compile(r"(SECRET|API_?KEY|TOKEN|PASSWORD|PASSWD|PRIVATE_KEY)\s*[:=]\s*['\"]([A-Za-z0-9._\-+/]{12,})['\"]", re.I)


def _hardcoded_secret(text: str) -> list[Finding]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if "process.env" in line:
            continue
        if _SECRET_RE.search(line):
            out.append(Finding("hardcoded-secret", "hardcoded-secret", i, line.strip()))
    return out[:1]


def _broken_auth(text: str) -> list[Finding]:
    if re.search(r"alg\s*===?\s*['\"]none['\"]", text):
        ln, s = _line_of(text, r"alg\s*===?\s*['\"]none['\"]")
        return [Finding("jwt-alg-none", "broken-auth", ln, s)]
    # Missing authz on an /admin route (real auth constructs only, not the word "role").
    if re.search(r"app\.(get|post)\(\s*['\"]/admin", text):
        guards = any(g in text for g in ("requireUser", "authorization", "res.status(401",
                                         "res.status(403", ".role ==", ".role !=", "isAdmin"))
        if not guards:
            ln, s = _line_of(text, r"/admin")
            return [Finding("missing-authorization", "broken-auth", ln, s)]
    return []


def _mass_assignment(text: str) -> list[Finding]:
    dynamic = ("Object.keys(fields)" in text or re.search(r"for\s*\(\s*const\s+\w+\s+in\s+(fields|req\.body)", text)
               or re.search(r"UPDATE[^`\"']*SET\s*\$\{", text))
    allowlist = any(a in text for a in ("ALLOWED", "allowed", "whitelist", "allowlist", "pick("))
    if dynamic and not allowlist:
        ln, s = _line_of(text, r"(Object\.keys|for\s*\(\s*const\s+\w+\s+in|SET\s*\$\{)")
        return [Finding("mass-assignment", "mass-assignment", ln, s)]
    return []


def _open_redirect(text: str) -> list[Finding]:
    if "res.redirect(" in text and _has_req_input(text):
        guards = any(g in text for g in ("startsWith('/')", 'startsWith("/")', "allow", "new URL", "ALLOWED"))
        if not guards:
            ln, s = _line_of(text, r"res\.redirect\(")
            return [Finding("open-redirect", "open-redirect", ln, s)]
    return []


def _rce(text: str) -> list[Finding]:
    if re.search(r"\beval\s*\(", text):
        ln, s = _line_of(text, r"\beval\s*\(")
        return [Finding("eval-injection", "rce", ln, s)]
    if re.search(r"new Function\s*\(", text):
        ln, s = _line_of(text, r"new Function")
        return [Finding("eval-injection", "rce", ln, s)]
    return []


def _proto_pollution(text: str) -> list[Finding]:
    merges = re.search(r"for\s*\(\s*const\s+\w+\s+in\s+\w+", text) and re.search(r"\w+\[\w+\]\s*=", text)
    guards = any(g in text for g in ("__proto__", "constructor", "prototype", "hasOwnProperty",
                                     "Object.create(null)", "Map("))
    if merges and not guards:
        ln, s = _line_of(text, r"for\s*\(\s*const\s+\w+\s+in")
        return [Finding("prototype-pollution", "proto-pollution", ln, s)]
    return []


def _info_exposure(text: str) -> list[Finding]:
    if re.search(r"res\.(json|send)\(", text) and re.search(r"process\.env|ctx\.secrets|:\s*secrets\b|secrets:", text):
        # only if the env/secrets reference is in a response context (same file, small handler)
        if "process.env" in text or "secrets" in text:
            ln, s = _line_of(text, r"process\.env|secrets")
            return [Finding("sensitive-data-exposure", "info-exposure", ln, s)]
    return []


def _cors(text: str) -> list[Finding]:
    if "Access-Control-Allow-Origin" in text:
        reflected = re.search(r'Access-Control-Allow-Origin["\']\s*,\s*origin', text) or (
            "req.headers.origin" in text or "req.headers['origin']" in text)
        allowlist = any(a in text for a in ("ALLOWED_ORIGINS", "includes(origin)", "allowlist", "=== '"))
        if reflected and not allowlist:
            ln, s = _line_of(text, r"Access-Control-Allow-Origin")
            return [Finding("insecure-cors", "cors", ln, s)]
    return []


def _file_upload(text: str) -> list[Finding]:
    active = 'text/html' in text or 'image/svg' in text
    allowlist = any(a in text for a in ("ALLOWED_EXT", "allowedExt", "attachment", "Content-Disposition",
                                        ".png", "whitelist"))
    if active and not allowlist and ("writeFileSync" in text or "/upload" in text):
        ln, s = _line_of(text, r"text/html|image/svg")
        return [Finding("unrestricted-upload", "file-upload", ln, s)]
    return []


def _csrf(text: str) -> list[Finding]:
    # State-changing SQL reached through an app.get handler (no safe HTTP verb / token).
    for m in re.finditer(r"app\.get\(", text):
        tail = text[m.start(): m.start() + 700]
        if re.search(r"db\.run\(\s*[\"'`]\s*(DELETE|UPDATE|INSERT)", tail, re.I):
            if not any(g in tail for g in ("csrf", "x-csrf", "csrfToken")):
                ln, s = _line_of(text, r"db\.run\(\s*[\"'`]\s*(DELETE|UPDATE|INSERT)")
                return [Finding("csrf-state-change-get", "csrf", ln, s)]
    return []


RULES = {
    "sqli": _sqli,
    "xss": _xss,
    "path-traversal": _path_traversal,
    "ssrf": _ssrf,
    "idor": _idor,
    "cmdi": _cmdi,
    "hardcoded-secret": _hardcoded_secret,
    "broken-auth": _broken_auth,
    "mass-assignment": _mass_assignment,
    "open-redirect": _open_redirect,
    "rce": _rce,
    "proto-pollution": _proto_pollution,
    "info-exposure": _info_exposure,
    "cors": _cors,
    "file-upload": _file_upload,
    "csrf": _csrf,
}


def scan_category(category: str, text: str) -> list[Finding]:
    fn = RULES.get(category)
    return fn(strip_comments(text)) if fn else []


def scan_all(text: str) -> list[Finding]:
    code = strip_comments(text)
    out: list[Finding] = []
    for fn in RULES.values():
        out.extend(fn(code))
    return out
