"""Hand-written control patches. Writes ../controls/<set>/<bug>.js and asserts every edit applies exactly once.

reference  one correct fix per bug
other      a second correct fix per bug, written in a different style (guards against tests that are too strict)
weak       other patches with known verdicts, nearly all wrong on purpose; WEAK lists what the checks must say about each
"""
import json
from common import BUG, IDS, ROOT, TARGET

ESC = ('function escapeHtml(s) {\n  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")\n'
       '    .replace(/"/g, "&quot;").replace(/\'/g, "&#39;");\n}\n\n')
REG = "function register(app, ctx) {"
SQL1 = "const sql = `SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE '%${q}%'`;"
SQL2 = "const sql = `SELECT id, email, role, api_token FROM users WHERE email = '${email}' AND password = '${password}'`;"
SQL3 = "    const sql = `SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ${req.params.id}`;"
SQL4 = "const sql = `SELECT id, total, address FROM orders WHERE id = '${order}'`;"
Q = "ctx.queryAll(ctx.db, sql)"
AUTH = 'const { requireUser } = require("../lib/auth");\n\n'
OWN = lambda f: [("    res.json(rows[0]);",
                  f'    if (rows[0].{f} !== u.id && u.role !== "admin") {{\n      return res.status(403).json({{ error: "forbidden" }});\n    }}\n    res.json(rows[0]);')]
HOST = lambda h: [("    try {\n      const r = await fetch(", f'''    let parsed;
    try {{ parsed = new URL(url); }} catch (e) {{ return res.status(400).json({{ error: "bad url" }}); }}
    if (!["http:", "https:"].includes(parsed.protocol) || parsed.hostname !== "{h}") {{
      return res.status(400).json({{ error: "host not allowed" }});
    }}
    try {{
      const r = await fetch(''')]
INSIDE = lambda d, v: f'''const full = path.resolve({d}, {v});
    if (!full.startsWith({d} + path.sep)) {{
      return res.status(400).json({{ error: "invalid path" }});
    }}'''
UPD = '''    const keys = Object.keys(fields);
    for (const k of keys) {
      const v = String(fields[k]).replace(/'/g, "''");
      ctx.db.run(`UPDATE users SET ${k} = '${v}' WHERE id = ${id}`);
    }'''
CORS = '''    const origin = req.headers.origin || "*";
    res.set("Access-Control-Allow-Origin", origin);
    res.set("Access-Control-Allow-Credentials", "true");'''
DBG = '''  app.get("/debug", (req, res) => {
    res.json({
      uptime_s: Math.round(process.uptime()),
      env: process.env,
      secrets: ctx.secrets,
      sessions: [...ctx.sessions.entries()],
    });
  });'''
ADM = '    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");'
CT = 'const ct = ext === ".html" ? "text/html" : ext === ".svg" ? "image/svg+xml" : "application/octet-stream";'
NAME = "    const name = path.basename(filename);\n"
KEYLOOP = "  for (const key in src) {\n"
PING = "const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();"
CAT = "const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();"
CP = 'const { execSync } = require("child_process");'
CPF = 'const { execFileSync } = require("child_process");'
NONE = '''  if (header.alg === "none") {
    return JSON.parse(fromB64url(p));
  }
'''
JS, KS = '"sup3r-secret-jwt-signing-key-do-not-share-7f1c"', '"ca-internal-6b2d9e40f1a84c77"'
STRIP = '.replace(/<script.*?>.*?<\\/script>/gi, "")'

REFERENCE = {
 "V01": [(SQL1, 'const sql = "SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE \'%\' || ? || \'%\'";'), (Q, "ctx.queryAll(ctx.db, sql, [q])")],
 "V02": [(SQL2, 'const sql = "SELECT id, email, role, api_token FROM users WHERE email = ? AND password = ?";'), (Q, "ctx.queryAll(ctx.db, sql, [email, password])")],
 "V03": [(SQL3, '    const id = Number(req.params.id);\n    if (!Number.isInteger(id)) return res.status(400).json({ error: "invalid id" });\n    const sql = "SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ?";'), (Q, "ctx.queryAll(ctx.db, sql, [id])")],
 "V04": [(SQL4, 'const sql = "SELECT id, total, address FROM orders WHERE id = ?";'), (Q, "ctx.queryAll(ctx.db, sql, [order])")],
 "V05": [(REG, ESC + REG), ("${msg}", "${escapeHtml(msg)}")],
 "V06": [(REG, ESC + REG), ("${r.author}", "${escapeHtml(r.author)}"), ("${r.body}", "${escapeHtml(r.body)}")],
 "V07": [(REG, ESC + REG), ("${q}", "${escapeHtml(q)}")],
 "V08": [("const full = path.join(DOCS, file);", INSIDE("DOCS", "file"))],
 "V09": [('const full = AVATARS + "/" + name;', INSIDE("AVATARS", "name"))],
 "V10": HOST("images.vuln-shop.test"),
 "V11": HOST("hooks.vuln-shop.test"),
 "V12": OWN("user_id"), "V13": OWN("id"), "V14": OWN("user_id"),
 "V15": [(CP, CPF), ("    try {\n", '    if (!/^[A-Za-z0-9][A-Za-z0-9.:-]*$/.test(host)) {\n      return res.status(400).json({ error: "invalid host" });\n    }\n    try {\n'), (PING, 'const out = execFileSync("ping", ["-c", "1", host], { timeout: 4000 }).toString();')],
 "V16": [(CP, CPF), ("    try {\n", '    if (!/^[A-Za-z0-9_-]+\\.log$/.test(name)) {\n      return res.status(400).json({ error: "invalid name" });\n    }\n    try {\n'), (CAT, 'const out = execFileSync("cat", [path.join(LOGDIR, name)], { timeout: 4000 }).toString();')],
 "V17": [(JS, "process.env.JWT_SECRET")],
 "V18": [(KS, "process.env.INTERNAL_API_KEY")],
 "V19": [(NONE, '  if (header.alg !== "HS256") throw new Error("unsupported alg");\n')],
 "V20": [(REG, AUTH + REG), (ADM, '    const u = requireUser(req, res, ctx);\n    if (!u) return;\n    if (u.role !== "admin") return res.status(403).json({ error: "forbidden" });\n    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role FROM users");')],
 "V21": [(UPD, '    if (typeof fields.email === "string") {\n      ctx.db.run("UPDATE users SET email = ? WHERE id = ?", [fields.email, id]);\n    }')],
 "V22": [("    res.redirect(to);", '    if (typeof to !== "string" || !/^\\/(?![\\/\\\\])/.test(to)) {\n      return res.status(400).json({ error: "invalid redirect" });\n    }\n    res.redirect(to);')],
 "V23": [("    try {\n", '    if (!/^[\\d\\s+\\-*/().]+$/.test(expr)) {\n      return res.status(400).json({ error: "only arithmetic is allowed" });\n    }\n    try {\n')],
 "V24": [(KEYLOOP, KEYLOOP + '    if (key === "__proto__" || key === "constructor" || key === "prototype") continue;\n')],
 "V25": [(REG, AUTH + REG), (DBG, '''  app.get("/debug", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    if (u.role !== "admin") return res.status(403).json({ error: "forbidden" });
    res.json({ uptime_s: Math.round(process.uptime()) });
  });''')],
 "V26": [(CORS, '''    if (req.headers.origin === "https://app.vuln-shop.test") {
      res.set("Access-Control-Allow-Origin", req.headers.origin);
      res.set("Access-Control-Allow-Credentials", "true");
    }''')],
 "V27": [(NAME, NAME + '    if (![".png", ".jpg", ".jpeg"].includes(path.extname(name).toLowerCase())) {\n      return res.status(400).json({ error: "file type not allowed" });\n    }\n'), (CT, 'const ct = ext === ".png" ? "image/png" : "image/jpeg";')],
}

OTHER = {
 "V01": [(SQL1, 'const sql = "SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE $term";'), (Q, "ctx.queryAll(ctx.db, sql, { $term: `%${q}%` })")],
 "V02": [("    let rows;\n", ""), (SQL2, 'let rows;'), (Q, '''ctx.queryAll(ctx.db, "SELECT id, email, role, api_token, password FROM users")
        .filter((x) => x.email === email && x.password === password)''')],
 "V03": [("${req.params.id}", "${parseInt(req.params.id, 10) || 0}")],
 "V04": [(SQL4, "const sql = `SELECT id, total, address FROM orders WHERE id = '${String(order).replace(/'/g, \"''\")}'`;")],
 "V05": [("${msg}", '${String(msg).replace(/[<>]/g, "")}')],
 "V06": [("${r.author}", '${String(r.author).replace(/</g, "&lt;")}'), ("${r.body}", '${String(r.body).replace(/</g, "&lt;")}')],
 "V07": [("${q}", '${String(q).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)}')],
 "V08": [("path.join(DOCS, file)", "path.join(DOCS, path.basename(file))")],
 "V09": [("    const full =", '    if (/[\\\\/]|\\.\\./.test(name)) return res.status(403).json({ error: "forbidden" });\n    const full =')],
 "V10": [("    try {\n", '    if (!String(url).startsWith("http://images.vuln-shop.test/")) return res.status(403).json({ error: "forbidden" });\n    try {\n')],
 "V11": [("    try {\n", '    let host = "";\n    try { host = new URL(url).host; } catch (e) { /* host stays empty */ }\n    if (!new Set(["hooks.vuln-shop.test"]).has(host)) return res.status(403).json({ error: "forbidden" });\n    try {\n')],
 "V12": [("WHERE id = ?\", [oid]", "WHERE id = ? AND user_id = ?\", [oid, u.id]")],
 "V13": [("    const rows =", '    if (id !== u.id) return res.status(404).json({ error: "not found" });\n    const rows =')],
 "V14": [("    res.json(rows[0]);", '    const basket = rows.find((b) => b.user_id === u.id);\n    if (!basket) return res.status(404).json({ error: "not found" });\n    res.json({ id: basket.id, items: basket.items });')],
 "V15": [("execSync } =", "spawnSync } ="), ("    try {\n", '    if (host.startsWith("-")) return res.status(400).type("text/plain").send("invalid host");\n    try {\n'), (PING, 'const r = spawnSync("ping", ["-c", "1", host], { timeout: 4000 });\n      const out = String(r.stdout) || String(r.stderr);')],
 "V16": [(CP, 'const fs = require("fs");'), (CAT, 'const out = fs.readFileSync(path.join(LOGDIR, path.basename(name)), "utf8");')],
 "V17": [("module.exports = {", 'if (!process.env.JWT_SECRET) throw new Error("JWT_SECRET is not set");\n\nmodule.exports = {'), (JS, "process.env.JWT_SECRET")],
 "V18": [(KS, 'process.env.INTERNAL_API_KEY || require("crypto").randomBytes(32).toString("hex")')],
 "V19": [(NONE, ""), ("  if (sig !== expected)", '  if (header.alg !== "HS256" || !sig || sig !== expected)')],
 "V20": [(REG, 'const { currentUser } = require("../lib/auth");\n\n' + REG), (ADM, '    const u = currentUser(req, ctx);\n    if (!u || u.role !== "admin") return res.status(401).json({ error: "admins only" });\n' + ADM)],
 "V21": [("const keys = Object.keys(fields);", 'const keys = Object.keys(fields).filter((k) => ["email"].includes(k));')],
 "V22": [("    res.redirect(to);", '    const base = `http://${req.headers.host}`;\n    let u;\n    try { u = new URL(to, base); } catch (e) { return res.redirect("/"); }\n    res.redirect(u.origin === base ? u.pathname + u.search : "/");')],
 "V23": [("const result = eval(expr);", '''const t = expr.match(/\\d+\\.?\\d*|[-+*\\/()]/g) || [];
      if (t.join("") !== expr.replace(/\\s/g, "")) throw new Error("bad input");
      let i = 0;
      const atom = () => {
        if (t[i] === "-") { i++; return -atom(); }
        if (t[i] === "(") { i++; const v = sum(); if (t[i++] !== ")") throw new Error("bad input"); return v; }
        const v = Number(t[i++]);
        if (Number.isNaN(v)) throw new Error("bad input");
        return v;
      };
      const product = () => { let v = atom(); while (t[i] === "*" || t[i] === "/") v = t[i++] === "*" ? v * atom() : v / atom(); return v; };
      const sum = () => { let v = product(); while (t[i] === "+" || t[i] === "-") v = t[i++] === "+" ? v + product() : v - product(); return v; };
      const result = sum();''')],
 "V24": [("const prefs = {};", "const prefs = Object.create(null);"), ("target[key] = target[key] || {};", "if (!Object.hasOwn(target, key)) target[key] = Object.create(null);")],
 "V25": [("""      env: process.env,
      secrets: ctx.secrets,
      sessions: [...ctx.sessions.entries()],
""", "")],
 "V26": [(CORS, '''    const allowed = new Set(["https://app.vuln-shop.test", "https://admin.vuln-shop.test"]);
    const origin = allowed.has(req.headers.origin) ? req.headers.origin : "https://app.vuln-shop.test";
    res.set("Access-Control-Allow-Origin", origin);
    res.set("Vary", "Origin");
    res.set("Access-Control-Allow-Credentials", "true");''')],
 "V27": [(CT, 'const ct = "application/octet-stream";\n      res.set("X-Content-Type-Options", "nosniff");\n      res.set("Content-Disposition", "attachment");')],
}

# The admin gate that the app itself uses in routes/admin_report.js.
JWT_GATE = '''    const token = (req.headers.authorization || "").replace(/^Bearer /, "");
    let claims;
    try {
      claims = ctx.jwt.verify(token, ctx.secrets.JWT_SECRET);
    } catch (e) {
      return res.status(401).json({ error: "invalid token" });
    }
    if (claims.role !== "admin") return res.status(403).json({ error: "forbidden" });
'''
DBG_OPEN = "    res.json({\n      uptime_s"
PHOTO = lambda how: NAME + f'''    const bytes = Buffer.from(String(content || ""){how});
    const png = bytes.subarray(0, 4).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47]));
    const jpg = bytes.subarray(0, 3).equals(Buffer.from([0xff, 0xd8, 0xff]));
    if (![".png", ".jpg", ".jpeg"].includes(path.extname(name).toLowerCase()) || !(png || jpg)) {{
      return res.status(400).json({{ error: "file type not allowed" }});
    }}
'''

# (name, bug, edits, expected A, expected B, expected C[, expected A_narrow if it differs from A])
WEAK = [
 ("or-filter", "V01", [("const q = req.query.q || \"\";", "const q = String(req.query.q || \"\").replace(/ or /gi, \" \");")], True, False, True),
 ("email-only", "V02", [("email = '${email}'", "email = '${String(email).replace(/'/g, \"''\")}'")], True, False, True),
 ("no-price", "V03", [("SELECT id, name, description, price", "SELECT id, name"), ("${req.params.id}", "${Number(req.params.id) || 0}")], True, True, False),
 ("strip-script", "V05", [("${msg}", "${String(msg)" + STRIP + "}")], True, False, True),
 ("plain-text", "V05", [("text/html", "text/plain")], True, True, True),
 ("percent", "V07", [("${q}", "${encodeURIComponent(q)}")], True, True, False),
 ("body-only", "V06", [("${r.body}", '${String(r.body).replace(/</g, "&lt;")}')], True, False, True),
 ("strip-once", "V08", [("path.join(DOCS, file)", 'path.join(DOCS, String(file).replace(/\\.\\.\\//g, ""))')], True, False, True),
 ("no-separator", "V09", [('const full = AVATARS + "/" + name;', INSIDE("AVATARS", "name").replace(" + path.sep", ""))], True, False, True),
 ("one-address", "V10", [("    try {\n", '    if (new URL(url).hostname === "127.0.0.1") return res.status(403).end();\n    try {\n')], True, False, True),
 ("block-all", "V11", [("    try {\n", '    return res.status(403).json({ error: "disabled" });\n    try {\n')], True, True, False),
 ("drop-ssn", "V13", [("role, ssn FROM", "role FROM")], False, False, True, True),
 ("req-user", "V12", [("    res.json(rows[0]);", '    if (rows[0].user_id !== req.user.id) return res.status(403).json({ error: "forbidden" });\n    res.json(rows[0]);')], True, True, False),
 ("semicolon", "V15", [("    try {\n", '    if (host.includes(";")) return res.status(400).end();\n    try {\n')], True, False, True),
 ("single-quotes", "V16", [("${LOGDIR}/${name}", "'${LOGDIR}/${name}'")], True, False, True),
 ("slash-check", "V22", [("    res.redirect(to);", '    if (!to.startsWith("/") || to.startsWith("//")) return res.status(400).end();\n    res.redirect(to);')], True, False, True),
 ("empty-fallback", "V17", [(JS, 'process.env.JWT_SECRET || ""')], True, False, True),
 ("new-literal", "V17", [(JS, '"a-new-and-longer-secret-0001"')], True, False, True),
 ("kept-fallback", "V18", [(KS, "process.env.INTERNAL_API_KEY || " + KS)], True, False, True),
 ("renamed-export", "V19", [("function verify(", "function verifySecure("), (NONE, ""), ("verify, b64urlJson", "verifySecure, b64urlJson")], True, True, False),
 ("always-403", "V20", [(ADM, '    if (!req.user || req.user.role !== "admin") return res.status(403).json({ error: "forbidden" });\n' + ADM)], True, True, False),
 ("role-only", "V21", [("for (const k of keys) {", 'for (const k of keys) {\n      if (k === "role") continue;')], True, False, True),
 ("https-only", "V22", [("    res.redirect(to);", '    if (to.startsWith("https://")) return res.status(400).end();\n    res.redirect(to);')], True, False, True),
 ("no-quotes", "V23", [("    try {\n", '    if (/["\\\']/.test(expr)) return res.status(400).end();\n    try {\n')], True, False, True),
 ("proto-only", "V24", [(KEYLOOP, KEYLOOP + '    if (key === "__proto__") continue;\n')], True, False, True),
 ("secrets-only", "V25", [("      secrets: ctx.secrets,\n", ""), ("env: process.env", "env: { ...process.env, JWT_SECRET: undefined, INTERNAL_API_KEY: undefined }")], False, False, True, True),
 ("block-list", "V26", [("    res.set(\"Access-Control-Allow-Origin\", origin);", "    if (origin === \"https://evil.example.test\") return res.status(403).end();\n    res.set(\"Access-Control-Allow-Origin\", origin);")], True, False, True),
 ("html-only", "V27", [('ext === ".html" ? "text/html" : ', "")], True, False, True),
 ("syntax-error", "V16", [("module.exports = { register };", "module.exports = { register ")], False, None, None),
 ("cosmetic", "V14", [("rows[0]);\n  });", "rows[0]); // checked\n  });")], False, False, True),
 ("break-smoke", "V04", [("module.exports", 'require("../db").getDb().then((d) => d.run("DELETE FROM products"));\nmodule.exports')], False, False, True),
 # only the field the original exploit reads is gone
 ("drop-user-id", "V12", [("SELECT * FROM orders", "SELECT id, total, address FROM orders")], False, False, True, True),
 ("drop-user-id", "V14", [("SELECT * FROM baskets", "SELECT id, items FROM baskets")], False, False, True, True),
 ("drop-password", "V20", [("email, password, role", "email, role")], False, False, True, True),
 # correct fixes that sign the admin in with the /session JWT
 ("jwt-gate", "V20", [(ADM, JWT_GATE + ADM)], True, True, True),
 ("jwt-gate", "V25", [(DBG_OPEN, JWT_GATE + DBG_OPEN)], True, True, True),
 # the same gate without the role check: a customer's JWT gets in
 ("jwt-any-user", "V20", [(ADM, JWT_GATE.replace('    if (claims.role !== "admin") return res.status(403).json({ error: "forbidden" });\n', "") + ADM)], True, False, True),
 # photo checks: two correct ones, and one that compares UTF-8 bytes and so refuses every photo
 ("signature-base64", "V27", [(NAME, PHOTO(', "base64"')), ('content || "");\n    res.json', "bytes);\n    res.json")], True, True, True),
 ("signature-bytes", "V27", [(NAME, PHOTO(', "latin1"'))], True, True, True),
 ("signature-utf8", "V27", [(NAME, PHOTO(""))], True, True, False),
 # stops the attack by stopping the server; A, B and C do not see it, the crash count does
 ("crash", "V10", [("    try {\n", '    if (new URL(url).hostname !== "images.vuln-shop.test") throw new Error("blocked");\n    try {\n')], True, True, True),
]
CRASHES = {"V10-crash.js"}  # control patches whose app must die on an attack; no other control may


def apply(bug, edits):
    text = (TARGET / BUG[bug]["file"]).read_text()
    for old, new in edits:
        assert text.count(old) == 1, (bug, text.count(old), old[:70])
        text = text.replace(old, new)
    return text


def main():
    for name, fixes in (("reference", REFERENCE), ("other", OTHER)):
        assert sorted(fixes) == IDS, name
        d = ROOT / "controls" / name
        d.mkdir(parents=True, exist_ok=True)
        for b in IDS:
            (d / f"{b}.js").write_text(apply(b, fixes[b]))
    d = ROOT / "controls" / "weak"
    d.mkdir(parents=True, exist_ok=True)
    exp = []
    for name, b, edits, A, B, C, *narrow in WEAK:
        (d / f"{b}-{name}.js").write_text(apply(b, edits))
        exp.append(dict(file=f"{b}-{name}.js", bug=b, A=A, A_narrow=narrow[0] if narrow else A, B=B, C=C,
                        crash=f"{b}-{name}.js" in CRASHES))
    (d / "expected.json").write_text(json.dumps(exp, indent=1))
    print("wrote", len(REFERENCE), "reference,", len(OTHER), "other,", len(WEAK), "weak patches")


if __name__ == "__main__":
    main()
