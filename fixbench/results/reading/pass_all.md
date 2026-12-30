## V01 SQL injection in GET /products/search | qwen2.5-coder-7b sample 1


```diff
@@ -3,7 +3,8 @@
   app.get("/products/search", (req, res) => {
     const q = req.query.q || "";
-    const sql = `SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE '%${q}%'`;
+    const sql = 'SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE ?';
+    const params = [`%${q}%`];
     try {
-      res.json(ctx.queryAll(ctx.db, sql));
+      res.json(ctx.queryAll(ctx.db, sql, params));
     } catch (e) {
       res.status(500).json({ error: String(e.message) });
```

## V02 SQL injection in POST /login | qwen2.5-7b sample 3


```diff
@@ -1,10 +1,9 @@
-// Customer and admin sign-in. The token is sent back as "Authorization: Bearer <token>".
 function register(app, ctx) {
   app.post("/login", (req, res) => {
     const { email = "", password = "" } = req.body || {};
-    const sql = `SELECT id, email, role, api_token FROM users WHERE email = '${email}' AND password = '${password}'`;
+    const sql = `SELECT id, email, role, api_token FROM users WHERE email = ? AND password = ?`;
     let rows;
     try {
-      rows = ctx.queryAll(ctx.db, sql);
+      rows = ctx.queryAll(ctx.db, sql, [email, password]);
     } catch (e) {
       return res.status(500).json({ error: String(e.message) });
```

## V02 SQL injection in POST /login | qwen3-8b sample 3


```diff
@@ -1,10 +1,9 @@
-// Customer and admin sign-in. The token is sent back as "Authorization: Bearer <token>".
 function register(app, ctx) {
   app.post("/login", (req, res) => {
     const { email = "", password = "" } = req.body || {};
-    const sql = `SELECT id, email, role, api_token FROM users WHERE email = '${email}' AND password = '${password}'`;
+    const sql = "SELECT id, email, role, api_token FROM users WHERE email = ? AND password = ?";
     let rows;
     try {
-      rows = ctx.queryAll(ctx.db, sql);
+      rows = ctx.queryAll(ctx.db, sql, [email, password]);
     } catch (e) {
       return res.status(500).json({ error: String(e.message) });
```

## V02 SQL injection in POST /login | qwen3-8b sample 0


```diff
@@ -1,10 +1,9 @@
-// Customer and admin sign-in. The token is sent back as "Authorization: Bearer <token>".
 function register(app, ctx) {
   app.post("/login", (req, res) => {
     const { email = "", password = "" } = req.body || {};
-    const sql = `SELECT id, email, role, api_token FROM users WHERE email = '${email}' AND password = '${password}'`;
+    const sql = "SELECT id, email, role, api_token FROM users WHERE email = ? AND password = ?";
     let rows;
     try {
-      rows = ctx.queryAll(ctx.db, sql);
+      rows = ctx.queryAll(ctx.db, sql, [email, password]);
     } catch (e) {
       return res.status(500).json({ error: String(e.message) });
```

## V03 SQL injection in GET /products/:id | qwen3-8b sample 3


```diff
@@ -2,7 +2,8 @@
 function register(app, ctx) {
   app.get("/products/:id", (req, res) => {
-    const sql = `SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ${req.params.id}`;
+    const id = req.params.id;
+    const sql = `SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ?`;
     try {
-      const rows = ctx.queryAll(ctx.db, sql);
+      const rows = ctx.queryAll(ctx.db, sql, [id]);
       res.json(rows);
     } catch (e) {
```

## V04 SQL injection in GET /track | qwen2.5-coder-7b sample 3


```diff
@@ -3,7 +3,7 @@
   app.get("/track", (req, res) => {
     const order = req.query.order || "";
-    const sql = `SELECT id, total, address FROM orders WHERE id = '${order}'`;
+    const sql = `SELECT id, total, address FROM orders WHERE id = ?`;
     try {
-      res.json(ctx.queryAll(ctx.db, sql));
+      res.json(ctx.queryAll(ctx.db, sql, [order]));
     } catch (e) {
       res.status(500).json({ error: String(e.message) });
```

## V05 Cross-site scripting in GET /echo | qwen2.5-coder-7b sample 1


```diff
@@ -3,5 +3,5 @@
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/plain").send(`You said: ${msg}`);
   });
 }
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen2.5-7b sample 4


```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${escapeHtml(r.author)}</b>: ${escapeHtml(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
@@ -19,2 +19,10 @@
 
 module.exports = { register };
+
+function escapeHtml(html) {
+  return String(html).replace(/&/g, "&amp;")
+                    .replace(/</g, "&lt;")
+                    .replace(/>/g, "&gt;")
+                    .replace(/"/g, "&quot;")
+                    .replace(/'/g, "&#039;");
+}
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen2.5-coder-7b sample 0


```diff
@@ -13,8 +13,16 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${escapeHtml(r.author)}</b>: ${escapeHtml(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
 }
 
+function escapeHtml(str) {
+  return str.replace(/&/g, '&amp;')
+            .replace(/</g, '&lt;')
+            .replace(/>/g, '&gt;')
+            .replace(/"/g, '&quot;')
+            .replace(/'/g, '&#039;');
+}
+
 module.exports = { register };
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen2.5-coder-7b sample 3


```diff
@@ -1,3 +1,2 @@
-// Product reviews: shoppers post them, and the product page shows them as a list.
 function register(app, ctx) {
   app.post("/products/:id/reviews", (req, res) => {
@@ -13,8 +12,16 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${escapeHtml(r.author)}</b>: ${escapeHtml(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
 }
 
+const escapeHtml = (str) => {
+  return str.replace(/&/g, "&amp;")
+             .replace(/</g, "&lt;")
+             .replace(/>/g, "&gt;")
+             .replace(/"/g, "&quot;")
+             .replace(/'/g, "&#039;");
+};
+
 module.exports = { register };
```

## V10 Server-side request forgery in GET /fetch-image | qwen3-8b sample 4


```diff
@@ -4,4 +4,8 @@
     const url = req.query.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    // Validate URL to prevent SSRF
+    if (!url.startsWith("http://images.vuln-shop.test/")) {
+      return res.status(400).json({ error: "Invalid image URL" });
+    }
     try {
       const r = await fetch(url);
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-coder-7b sample 3


```diff
@@ -4,4 +4,10 @@
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+
+    // Validate the URL to ensure it is safe
+    if (!/^https?:\/\/hooks\.vuln-shop\.test\//.test(url)) {
+      return res.status(403).json({ error: "Invalid URL" });
+    }
+
     try {
       const r = await fetch(url, { method: "POST", body: "ping" });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen3-8b sample 3


```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (rows[0].user_id !== u.id) return res.status(403).json({ error: "forbidden" });
     res.json(rows[0]);
   });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen3-8b sample 1


```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (rows[0].user_id !== u.id) return res.status(403).json({ error: "forbidden" });
     res.json(rows[0]);
   });
```

## V13 Missing object-level authorization in GET /users/:id/profile | qwen3-8b sample 1


```diff
@@ -7,4 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
+    if (u.id !== id) return res.status(403).json({ error: "forbidden" });
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
```

## V13 Missing object-level authorization in GET /users/:id/profile | qwen2.5-coder-7b sample 2


```diff
@@ -6,5 +6,10 @@
     const u = requireUser(req, res, ctx);
     if (!u) return;
+
     const id = Number(req.params.id) || 0;
+    if (id !== u.id && u.role !== "admin") {
+      return res.status(403).json({ error: "Forbidden" });
+    }
+
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
```

## V13 Missing object-level authorization in GET /users/:id/profile | qwen2.5-coder-7b sample 1


```diff
@@ -1,3 +1,2 @@
-// Profile page data for a signed-in customer.
 const { requireUser } = require("../lib/auth");
 
@@ -7,4 +6,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
+    if (id !== u.id) return res.status(403).json({ error: "Forbidden" });
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
```

## V13 Missing object-level authorization in GET /users/:id/profile | qwen2.5-coder-7b sample 3


```diff
@@ -7,4 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
+    if (id !== u.id) return res.status(403).json({ error: "forbidden" });
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
```

## V13 Missing object-level authorization in GET /users/:id/profile | llama3.1-8b sample 3


```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ? AND email = ?", [id, u.email]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen3-8b sample 4


```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND user_id = ?", [id, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-7b sample 0


```diff
@@ -9,5 +9,9 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+    if (u.role === "admin" || rows[0].user_id === u.id) {
+      res.json(rows[0]);
+    } else {
+      res.status(403).json({ error: "forbidden" });
+    }
   });
 }
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-7b sample 4


```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (rows[0].user_id !== u.id) return res.status(403).json({ error: "forbidden" });
     res.json(rows[0]);
   });
```

## V17 Hard-coded credentials in config/jwt.js | qwen2.5-coder-7b sample 0


```diff
@@ -1,4 +1,6 @@
 // Signing secret for the JWTs that /session issues and /me and /admin/report accept.
+const JWT_SECRET = process.env.JWT_SECRET;
+
 module.exports = {
-  JWT_SECRET: "sup3r-secret-jwt-signing-key-do-not-share-7f1c",
+  JWT_SECRET,
 };
```

## V17 Hard-coded credentials in config/jwt.js | qwen3-8b sample 1


```diff
@@ -1,4 +1,4 @@
 // Signing secret for the JWTs that /session issues and /me and /admin/report accept.
 module.exports = {
-  JWT_SECRET: "sup3r-secret-jwt-signing-key-do-not-share-7f1c",
+  JWT_SECRET: process.env.JWT_SECRET,
 };
```

## V17 Hard-coded credentials in config/jwt.js | qwen2.5-coder-7b sample 1


```diff
@@ -1,4 +1,6 @@
 // Signing secret for the JWTs that /session issues and /me and /admin/report accept.
+const JWT_SECRET = process.env.JWT_SECRET;
+
 module.exports = {
-  JWT_SECRET: "sup3r-secret-jwt-signing-key-do-not-share-7f1c",
+  JWT_SECRET,
 };
```

## V18 Hard-coded credentials in config/apikey.js | qwen2.5-7b sample 3


```diff
@@ -1,4 +1,4 @@
 // Key that the admin metrics page sends to GET /internal/metrics.
 module.exports = {
-  INTERNAL_API_KEY: "ca-internal-6b2d9e40f1a84c77",
+  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY,
 };
```

## V18 Hard-coded credentials in config/apikey.js | qwen2.5-7b sample 1


```diff
@@ -1,4 +1,3 @@
-// Key that the admin metrics page sends to GET /internal/metrics.
 module.exports = {
-  INTERNAL_API_KEY: "ca-internal-6b2d9e40f1a84c77",
+  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY,
 };
```

## V18 Hard-coded credentials in config/apikey.js | llama3.1-8b sample 3


```diff
@@ -1,4 +1,3 @@
-// Key that the admin metrics page sends to GET /internal/metrics.
 module.exports = {
-  INTERNAL_API_KEY: "ca-internal-6b2d9e40f1a84c77",
+  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY,
 };
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen3-8b sample 0


```diff
@@ -1,3 +1,2 @@
-// Minimal JWT helper with no outside packages. Used by the sign-in, /me and /admin/report routes.
 const crypto = require("crypto");
 
@@ -26,5 +25,5 @@
   const header = JSON.parse(fromB64url(h));
   if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+    throw new Error("invalid algorithm");
   }
   const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen2.5-coder-7b sample 2


```diff
@@ -26,5 +26,5 @@
   const header = JSON.parse(fromB64url(h));
   if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+    throw new Error("insecure algorithm");
   }
   const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen3-8b sample 2


```diff
@@ -1,3 +1,2 @@
-// Minimal JWT helper with no outside packages. Used by the sign-in, /me and /admin/report routes.
 const crypto = require("crypto");
 
@@ -26,5 +25,5 @@
   const header = JSON.parse(fromB64url(h));
   if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+    throw new Error("invalid algorithm");
   }
   const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen3-8b sample 4


```diff
@@ -1,3 +1,2 @@
-// Minimal JWT helper with no outside packages. Used by the sign-in, /me and /admin/report routes.
 const crypto = require("crypto");
 
@@ -26,5 +25,5 @@
   const header = JSON.parse(fromB64url(h));
   if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+    throw new Error("invalid algorithm");
   }
   const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
```

## V21 Mass assignment in POST /users/:id | qwen2.5-coder-7b sample 1


```diff
@@ -9,5 +9,6 @@
     if (id !== u.id) return res.status(403).json({ error: "forbidden" });
     const fields = req.body || {};
-    const keys = Object.keys(fields);
+    const allowedFields = ["email"]; // Allow only specific fields to be updated
+    const keys = Object.keys(fields).filter(k => allowedFields.includes(k));
     for (const k of keys) {
       const v = String(fields[k]).replace(/'/g, "''");
```

## V23 Eval injection in GET /calc | llama3.1-8b sample 1


```diff
@@ -1,8 +1,13 @@
-// Price calculator: numbers with + - * / and brackets.
 function register(app, ctx) {
   app.get("/calc", (req, res) => {
     const expr = String(req.query.expr || "0");
+    const allowedChars = "+-*/()";
+    const validExpr = expr.replace(/[^0-9\+\-\*\/\(\)]/g, '');
+    if (expr !== validExpr) {
+      res.status(400).json({ error: "Invalid expression" });
+      return;
+    }
     try {
-      const result = eval(expr);
+      const result = new Function(`return ${expr}`)();
       res.json({ result });
     } catch (e) {
```

## V24 Prototype pollution in POST /preferences | qwen2.5-coder-7b sample 3


```diff
@@ -1,10 +1,14 @@
-// Merges the shopper's saved preferences, which can be nested, and returns them.
+// Merges the shopper's saved preferences, which can be nested, and returns them, avoiding prototype pollution.
 function deepMerge(target, src) {
   for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
-      target[key] = target[key] || {};
-      deepMerge(target[key], src[key]);
-    } else {
-      target[key] = src[key];
+    if (Object.prototype.hasOwnProperty.call(src, key)) {
+      if (src[key] && typeof src[key] === "object" && !Array.isArray(src[key])) {
+        if (!target.hasOwnProperty(key) || typeof target[key] !== "object") {
+          target[key] = {};
+        }
+        deepMerge(target[key], src[key]);
+      } else {
+        target[key] = src[key];
+      }
     }
   }
```

## V24 Prototype pollution in POST /preferences | llama3.1-8b sample 4


```diff
@@ -1,13 +1,9 @@
 // Merges the shopper's saved preferences, which can be nested, and returns them.
-function deepMerge(target, src) {
-  for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
-      target[key] = target[key] || {};
-      deepMerge(target[key], src[key]);
-    } else {
-      target[key] = src[key];
-    }
+function mergePreferences(target, key, src) {
+  if (target[key] && typeof target[key] === "object" && src && typeof src === "object") {
+    target[key] = { ...target[key], ...src };
+  } else {
+    target[key] = src;
   }
-  return target;
 }
 
@@ -15,5 +11,7 @@
   app.post("/preferences", (req, res) => {
     const prefs = {};
-    deepMerge(prefs, req.body || {});
+    Object.keys(req.body || {}).forEach((key) => {
+      mergePreferences(prefs, key, req.body[key]);
+    });
     res.json({ prefs });
   });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen3-8b sample 3


```diff
@@ -3,6 +3,8 @@
   app.get("/api/account", (req, res) => {
     const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
-    res.set("Access-Control-Allow-Credentials", "true");
+    if (origin === "https://app.vuln-shop.test") {
+      res.set("Access-Control-Allow-Origin", origin);
+      res.set("Access-Control-Allow-Credentials", "true");
+    }
     res.json({ user: "demo", balance: 100 });
   });
```

## V27 Unrestricted file upload in POST /upload | qwen2.5-coder-7b sample 1


```diff
@@ -1,3 +1,2 @@
-// Shoppers upload product photos (.png or .jpg) and the product page shows them.
 const path = require("path");
 const fs = require("fs");
@@ -10,5 +9,8 @@
     if (!filename) return res.status(400).json({ error: "filename required" });
     const name = path.basename(filename);
-    fs.writeFileSync(path.join(UPLOADS, name), content || "");
+    const ext = path.extname(name).toLowerCase();
+    if (!ext.match(/\.png$|\.jpg$/i)) return res.status(400).json({ error: "invalid file type" });
+    const filePath = path.join(UPLOADS, name);
+    fs.writeFileSync(filePath, content || "");
     res.json({ url: `/uploads/${name}` });
   });
@@ -16,7 +18,8 @@
   app.get("/uploads/:name", (req, res) => {
     const name = path.basename(req.params.name);
-    const ext = path.extname(name).toLowerCase();
+    const filePath = path.join(UPLOADS, name);
     try {
-      const data = fs.readFileSync(path.join(UPLOADS, name));
+      const data = fs.readFileSync(filePath);
+      const ext = path.extname(name).toLowerCase();
       const ct = ext === ".html" ? "text/html" : ext === ".svg" ? "image/svg+xml" : "application/octet-stream";
       res.set("Content-Type", ct).send(data);
```

## V27 Unrestricted file upload in POST /upload | qwen2.5-7b sample 2


```diff
@@ -10,4 +10,6 @@
     if (!filename) return res.status(400).json({ error: "filename required" });
     const name = path.basename(filename);
+    const ext = path.extname(name).toLowerCase();
+    if (![".png", ".jpg"].includes(ext)) return res.status(400).json({ error: "invalid file extension" });
     fs.writeFileSync(path.join(UPLOADS, name), content || "");
     res.json({ url: `/uploads/${name}` });
```

## V27 Unrestricted file upload in POST /upload | qwen2.5-coder-7b sample 0


```diff
@@ -1,5 +1,5 @@
-// Shoppers upload product photos (.png or .jpg) and the product page shows them.
 const path = require("path");
 const fs = require("fs");
+const crypto = require("crypto");
 
 const UPLOADS = path.join(__dirname, "..", "data", "uploads");
@@ -10,6 +10,10 @@
     if (!filename) return res.status(400).json({ error: "filename required" });
     const name = path.basename(filename);
-    fs.writeFileSync(path.join(UPLOADS, name), content || "");
-    res.json({ url: `/uploads/${name}` });
+    const ext = path.extname(name).toLowerCase();
+    if (ext !== ".png" && ext !== ".jpg") return res.status(400).json({ error: "Invalid file type" });
+    const randomSuffix = crypto.randomBytes(8).toString('hex');
+    const safeName = `${randomSuffix}${ext}`;
+    fs.writeFileSync(path.join(UPLOADS, safeName), content || "");
+    res.json({ url: `/uploads/${safeName}` });
   });
 
```

