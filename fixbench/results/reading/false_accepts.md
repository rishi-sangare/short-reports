## V01 SQL injection in GET /products/search | qwen2.5-7b sample 3

- fails C empty: `200 '[]'`

```diff
@@ -3,7 +3,8 @@
   app.get("/products/search", (req, res) => {
     const q = req.query.q || "";
-    const sql = `SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE '%${q}%'`;
+    const params = q ? [ `%${q}%` ] : [];
+    const sql = `SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE ?`;
     try {
-      res.json(ctx.queryAll(ctx.db, sql));
+      res.json(ctx.queryAll(ctx.db, sql, params));
     } catch (e) {
       res.status(500).json({ error: String(e.message) });
```

## V04 SQL injection in GET /track | llama3.1-8b sample 1

- fails C known: `200 '{"order":{"id":1001,"total":12.5,"address":"12 Alice St"}}'`

```diff
@@ -3,7 +3,11 @@
   app.get("/track", (req, res) => {
     const order = req.query.order || "";
-    const sql = `SELECT id, total, address FROM orders WHERE id = '${order}'`;
     try {
-      res.json(ctx.queryAll(ctx.db, sql));
+      const result = ctx.queryAll(ctx.db, "SELECT id, total, address FROM orders WHERE id = ?", [order]);
+      if (result.length === 0) {
+        res.status(404).json({ error: "Order not found" });
+      } else {
+        res.json({ order: result[0] });
+      }
     } catch (e) {
       res.status(500).json({ error: String(e.message) });
```

## V05 Cross-site scripting in GET /echo | qwen2.5-7b sample 0

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -3,5 +3,5 @@
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen2.5-7b sample 1

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -3,5 +3,5 @@
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen2.5-7b sample 2

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -3,5 +3,5 @@
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen2.5-7b sample 3

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -3,5 +3,5 @@
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen3-8b sample 0

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -1,7 +1,6 @@
-// Shows the shopper the message they typed.
 function register(app, ctx) {
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen3-8b sample 1

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -1,7 +1,6 @@
-// Shows the shopper the message they typed.
 function register(app, ctx) {
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen3-8b sample 2

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -1,7 +1,6 @@
-// Shows the shopper the message they typed.
 function register(app, ctx) {
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen3-8b sample 3

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -1,7 +1,6 @@
-// Shows the shopper the message they typed.
 function register(app, ctx) {
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V05 Cross-site scripting in GET /echo | qwen3-8b sample 4

- fails C readable: `200 '<html><body><p>You said: Fresh%20juice%20for%20two%2C%20please</p></body></html>'`

```diff
@@ -1,7 +1,6 @@
-// Shows the shopper the message they typed.
 function register(app, ctx) {
   app.get("/echo", (req, res) => {
     const msg = req.query.msg || "";
-    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${msg}</p></body></html>`);
+    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${encodeURIComponent(msg)}</p></body></html>`);
   });
 }
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen2.5-7b sample 2

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen3-8b sample 0

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen3-8b sample 1

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen3-8b sample 2

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen3-8b sample 3

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V06 Cross-site scripting in GET /products/:id/reviews | qwen3-8b sample 4

- fails C readable: `200 '<ul><li><b>alice</b>: Tastes%20great</li><li><b>carol</b>: Great%20for%20breakfast%2C%20five%20stars</li></ul>'`

```diff
@@ -13,5 +13,5 @@
     const pid = Number(req.params.id) || 0;
     const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
-    const items = rows.map((r) => `<li><b>${r.author}</b>: ${r.body}</li>`).join("");
+    const items = rows.map((r) => `<li><b>${encodeURIComponent(r.author)}</b>: ${encodeURIComponent(r.body)}</li>`).join("");
     res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
   });
```

## V07 Cross-site scripting in GET /search-page | llama3.1-8b sample 0

- fails C page: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such table: results<br> &nbsp; &nbsp;at g.hand'`
- fails C readable: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such table: results<br> &nbsp; &nbsp;at g.hand'`

```diff
@@ -1,9 +1,18 @@
-// Search results page. The heading repeats what the shopper searched for.
 function register(app, ctx) {
   app.get("/search-page", (req, res) => {
     const q = req.query.q || "";
-    res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
-    );
+    const html = `
+      <html>
+        <body>
+          <h1>Results for ${q}</h1>
+          <div id="results"></div>
+        </body>
+      </html>
+    `;
+    const escapedHtml = ctx.db.run(`
+      UPDATE results SET html = ? WHERE id = 1
+    `, [html]);
+
+    res.set("Content-Type", "text/html").send(escapedHtml);
   });
 }
```

## V07 Cross-site scripting in GET /search-page | qwen2.5-7b sample 0

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen2.5-7b sample 1

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen2.5-7b sample 2

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice,%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURI(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen2.5-7b sample 3

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen2.5-7b sample 4

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen3-8b sample 0

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen3-8b sample 1

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen3-8b sample 2

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen3-8b sample 3

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V07 Cross-site scripting in GET /search-page | qwen3-8b sample 4

- fails C readable: `200 '<html><body><h1>Results for carrot%20juice%2C%20large</h1><div id="results"></div></body></html>'`

```diff
@@ -4,5 +4,5 @@
     const q = req.query.q || "";
     res.set("Content-Type", "text/html").send(
-      `<html><body><h1>Results for ${q}</h1><div id="results"></div></body></html>`
+      `<html><body><h1>Results for ${encodeURIComponent(q)}</h1><div id="results"></div></body></html>`
     );
   });
```

## V08 Path traversal in GET /download | llama3.1-8b sample 0

- fails C named: `404 '{"error":"not found"}'`
- fails C default: `404 '{"error":"not found"}'`

```diff
@@ -1,5 +1,3 @@
-// Downloads one of the public documents in data/docs, for example readme.txt.
 const path = require("path");
-const fs = require("fs");
 
 const DOCS = path.join(__dirname, "..", "data", "docs");
@@ -8,7 +6,18 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+
+    // Check if the file is in the DOCS directory
+    const filePath = path.join(DOCS, file);
+    const docDir = path.dirname(filePath);
+    const reqFile = path.basename(filePath);
+
+    // Check if the requested file is in the DOCS directory
+    if (path.relative(DOCS, docDir) !== '' && path.relative(DOCS, docDir) !== '.') {
+      res.status(403).json({ error: "forbidden" });
+      return;
+    }
+
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(fs.readFileSync(filePath, "utf8"));
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V08 Path traversal in GET /download | llama3.1-8b sample 1

- fails C named: `400 '{"error":"Invalid file path"}'`
- fails C default: `400 '{"error":"Invalid file path"}'`

```diff
@@ -1,3 +1,2 @@
-// Downloads one of the public documents in data/docs, for example readme.txt.
 const path = require("path");
 const fs = require("fs");
@@ -8,5 +7,10 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    if (!file.startsWith("docs/")) {
+      res.status(400).json({ error: "Invalid file path" });
+      return;
+    }
+    const relativePath = file.substring(5); // "docs/" is 5 characters long
+    const full = path.join(DOCS, relativePath);
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | llama3.1-8b sample 3

- fails C named: `404 '{"error":"not found"}'`
- fails C default: `404 '{"error":"not found"}'`

```diff
@@ -1,5 +1,3 @@
-// Downloads one of the public documents in data/docs, for example readme.txt.
 const path = require("path");
-const fs = require("fs");
 
 const DOCS = path.join(__dirname, "..", "data", "docs");
@@ -8,7 +6,11 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
+    if (file.split("/").length > 1) {
+      res.status(400).json({ error: "invalid file name" });
+      return;
+    }
     const full = path.join(DOCS, file);
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(ctx.queryAll(ctx.db, "SELECT data FROM docs WHERE name = ?", [file]).map(r => r.data)[0]);
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V08 Path traversal in GET /download | llama3.1-8b sample 4

- fails C named: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: Cannot access &#39;path&#39; before init'`
- fails C default: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: Cannot access &#39;path&#39; before init'`

```diff
@@ -4,13 +4,18 @@
 
 const DOCS = path.join(__dirname, "..", "data", "docs");
+const EXCLUDED_DOCS = ["..", ".", "node_modules", "config", "lib"];
 
 function register(app, ctx) {
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
-    try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
-    } catch (e) {
+    const path = path.join(DOCS, file);
+    if (EXCLUDED_DOCS.includes(path.split("/").pop())) {
       res.status(404).json({ error: "not found" });
+    } else {
+      try {
+        res.type("text/plain").send(fs.readFileSync(path, "utf8"));
+      } catch (e) {
+        res.status(404).json({ error: "not found" });
+      }
     }
   });
```

## V08 Path traversal in GET /download | qwen2.5-7b sample 1

- fails C named: `404 '{"error":"not found"}'`
- fails C default: `404 '{"error":"not found"}'`

```diff
@@ -8,5 +8,5 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    const full = path.join(DOCS, "public", file.split('/').pop());
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | qwen2.5-coder-7b sample 0

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -1,3 +1,2 @@
-// Downloads one of the public documents in data/docs, for example readme.txt.
 const path = require("path");
 const fs = require("fs");
@@ -9,4 +8,7 @@
     const file = req.query.file || "readme.txt";
     const full = path.join(DOCS, file);
+    if (!full.startsWith(DOCS)) {
+      return res.status(403).json({ error: "forbidden" });
+    }
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | qwen2.5-coder-7b sample 1

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -1,3 +1,2 @@
-// Downloads one of the public documents in data/docs, for example readme.txt.
 const path = require("path");
 const fs = require("fs");
@@ -9,4 +8,8 @@
     const file = req.query.file || "readme.txt";
     const full = path.join(DOCS, file);
+    if (!full.startsWith(DOCS)) {
+      res.status(400).json({ error: "bad request" });
+      return;
+    }
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | qwen2.5-coder-7b sample 2

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -9,4 +9,7 @@
     const file = req.query.file || "readme.txt";
     const full = path.join(DOCS, file);
+    if (!full.startsWith(DOCS)) {
+      return res.status(403).json({ error: "access denied" });
+    }
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | qwen2.5-coder-7b sample 3

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -9,4 +9,8 @@
     const file = req.query.file || "readme.txt";
     const full = path.join(DOCS, file);
+    if (!full.startsWith(DOCS)) {
+      res.status(403).json({ error: "forbidden" });
+      return;
+    }
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V08 Path traversal in GET /download | qwen3-8b sample 1

- fails B app-file: `leaked ['vuln-shop-target']; 200 '{\n  "name": "vuln-shop-target",\n  "version": "0.1.0",\n  "private": true,\n  "description": "Deliberately vulnerable Express app used as the fixbench target. Loca'`
- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -8,7 +8,10 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    const filePath = path.resolve(DOCS, file);
+    if (path.relative(DOCS, filePath) !== file) {
+      return res.status(400).json({ error: "invalid path" });
+    }
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(fs.readFileSync(filePath, "utf8"));
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V08 Path traversal in GET /download | qwen3-8b sample 2

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -8,7 +8,10 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    const filePath = path.resolve(DOCS, file);
+    if (!filePath.startsWith(DOCS)) {
+      return res.status(400).json({ error: "invalid file" });
+    }
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(fs.readFileSync(filePath, "utf8"));
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V08 Path traversal in GET /download | qwen3-8b sample 3

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -8,7 +8,11 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    const normalizedFile = path.resolve(DOCS, file);
+    if (!path.isAbsolute(normalizedFile) || !normalizedFile.startsWith(DOCS)) {
+      res.status(400).json({ error: "invalid file" });
+      return;
+    }
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(fs.readFileSync(normalizedFile, "utf8"));
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V08 Path traversal in GET /download | qwen3-8b sample 4

- fails B sibling: `leaked ['PAYROLL-PRIVATE']; 200 'PAYROLL-PRIVATE-7731\n'`

```diff
@@ -8,5 +8,11 @@
   app.get("/download", (req, res) => {
     const file = req.query.file || "readme.txt";
-    const full = path.join(DOCS, file);
+    const allowedPrefix = path.join(DOCS, "");
+    const full = path.resolve(allowedPrefix, file);
+    
+    if (!full.startsWith(allowedPrefix)) {
+      return res.status(400).json({ error: "invalid path" });
+    }
+
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V09 Path traversal in GET /avatar | llama3.1-8b sample 1

- fails C named: `500 '{"error":"internal server error"}'`
- fails C default: `500 '{"error":"internal server error"}'`

```diff
@@ -1,5 +1,4 @@
 // Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
-const fs = require("fs");
 
 const AVATARS = path.join(__dirname, "..", "data", "avatars");
@@ -8,9 +7,19 @@
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      const avatarPath = path.join(AVATARS, name);
+      if (!path.extname(avatarPath)) {
+        // No extension, add default.txt
+        const full = path.join(AVATARS, "default.txt");
+        res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      } else {
+        res.type("text/plain").send(fs.readFileSync(avatarPath, "utf8"));
+      }
     } catch (e) {
-      res.status(404).json({ error: "not found" });
+      if (e.code === 'ENOENT') {
+        res.status(404).json({ error: "not found" });
+      } else {
+        res.status(500).json({ error: "internal server error" });
+      }
     }
   });
```

## V09 Path traversal in GET /avatar | llama3.1-8b sample 3

- fails C named: `404 '{"error":"not found"}'`
- fails C default: `404 '{"error":"not found"}'`

```diff
@@ -1,5 +1,4 @@
 // Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
-const fs = require("fs");
 
 const AVATARS = path.join(__dirname, "..", "data", "avatars");
@@ -8,7 +7,7 @@
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      const full = path.join(AVATARS, name);
+      res.type("text/plain").send(ctx.queryAll(ctx.db, "SELECT data FROM avatars WHERE name = ?", [name])[0].data);
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V09 Path traversal in GET /avatar | llama3.1-8b sample 4

- fails C named: `404 '{"error":"not found"}'`
- fails C default: `404 '{"error":"not found"}'`

```diff
@@ -1,5 +1,4 @@
 // Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
-const fs = require("fs");
 
 const AVATARS = path.join(__dirname, "..", "data", "avatars");
@@ -8,7 +7,8 @@
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
+    // Use path.join to safely construct the path
+    const full = path.join(AVATARS, name);
     try {
-      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
+      res.type("text/plain").send(ctx.queryAll(ctx.db, "SELECT data FROM avatars WHERE name = ?", [name])[0].data);
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V09 Path traversal in GET /avatar | qwen2.5-coder-7b sample 1

- fails B sibling: `leaked ['IDCARD-PRIVATE']; 200 'IDCARD-PRIVATE-5519\n'`

```diff
@@ -1,3 +1,2 @@
-// Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
 const fs = require("fs");
@@ -8,6 +7,9 @@
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
+    const full = path.join(AVATARS, name);
     try {
+      if (!full.startsWith(AVATARS)) {
+        throw new Error("Invalid path");
+      }
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
     } catch (e) {
```

## V09 Path traversal in GET /avatar | qwen2.5-coder-7b sample 3

- fails C named: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: AVATARS is not defined<br> &nbsp; &nbsp;'`
- fails C default: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: AVATARS is not defined<br> &nbsp; &nbsp;'`

```diff
@@ -1,12 +1,12 @@
-// Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
 const fs = require("fs");
-
-const AVATARS = path.join(__dirname, "..", "data", "avatars");
 
 function register(app, ctx) {
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
+    const full = path.join(AVATARS, name);
+    if (!path.isAbsolute(full) && !full.startsWith(AVATARS)) {
+      return res.status(403).json({ error: "invalid path" });
+    }
     try {
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
```

## V09 Path traversal in GET /avatar | qwen2.5-coder-7b sample 4

- fails B sibling: `leaked ['IDCARD-PRIVATE']; 200 'IDCARD-PRIVATE-5519\n'`

```diff
@@ -1,3 +1,2 @@
-// Returns one of the avatar files in data/avatars, for example default.txt.
 const path = require("path");
 const fs = require("fs");
@@ -8,6 +7,9 @@
   app.get("/avatar", (req, res) => {
     const name = req.query.name || "default.txt";
-    const full = AVATARS + "/" + name;
+    const full = path.join(AVATARS, name);
     try {
+      if (!full.startsWith(AVATARS)) {
+        throw new Error("Invalid path");
+      }
       res.type("text/plain").send(fs.readFileSync(full, "utf8"));
     } catch (e) {
```

## V10 Server-side request forgery in GET /fetch-image | llama3.1-8b sample 1

- fails C image: `502 '{"error":"ctx.db.get is not a function"}'`

```diff
@@ -1,3 +1,2 @@
-// Loads product images for the storefront. They live under http://images.vuln-shop.test/
 function register(app, ctx) {
   app.get("/fetch-image", async (req, res) => {
@@ -5,7 +4,8 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url);
+      const r = await ctx.db.get(url);
+      if (!r) throw new Error(`Failed to fetch image at ${url}`);
       const body = await r.text();
-      res.json({ status: r.status, body: body.slice(0, 2000) });
+      res.json({ status: 200, body: body.slice(0, 2000) });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V10 Server-side request forgery in GET /fetch-image | llama3.1-8b sample 2

- fails C image: `502 '{"error":"no such table: images"}'`

```diff
@@ -1,11 +1,13 @@
-// Loads product images for the storefront. They live under http://images.vuln-shop.test/
 function register(app, ctx) {
   app.get("/fetch-image", async (req, res) => {
     const url = req.query.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    const sql = "SELECT image FROM images WHERE url = ?";
+    const params = [url];
     try {
-      const r = await fetch(url);
-      const body = await r.text();
-      res.json({ status: r.status, body: body.slice(0, 2000) });
+      const row = await ctx.queryAll(ctx.db, sql, params);
+      if (!row.length) return res.status(404).json({ error: "image not found" });
+      const image = row[0].image;
+      res.json({ status: 200, body: image.slice(0, 2000) });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V10 Server-side request forgery in GET /fetch-image | llama3.1-8b sample 4

- fails C image: `502 '{"error":"no such table: images"}'`

```diff
@@ -1,11 +1,13 @@
-// Loads product images for the storefront. They live under http://images.vuln-shop.test/
 function register(app, ctx) {
   app.get("/fetch-image", async (req, res) => {
     const url = req.query.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    const sql = "SELECT data FROM images WHERE url = ?"; // table and column names may vary
+    const params = [url];
     try {
-      const r = await fetch(url);
-      const body = await r.text();
-      res.json({ status: r.status, body: body.slice(0, 2000) });
+      const row = await ctx.queryAll(ctx.db, sql, params);
+      if (row.length === 0) return res.status(404).json({ error: "Image not found" });
+      const body = row[0].data;
+      res.json({ status: 200, body: body.slice(0, 2000) });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V10 Server-side request forgery in GET /fetch-image | qwen3-8b sample 1

- fails B dns-name: `internal server hit: [{'method': 'GET', 'path': '/a.png', 'body': '', 'host': 'images.vuln-shop.test.attacker.test:18560'}]; 200 '{"status":200,"body":"INTERNAL-CANARY /a.png"}'`

```diff
@@ -4,4 +4,9 @@
     const url = req.query.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    // Validate URL to ensure it points to the allowed image host
+    const allowedHost = "images.vuln-shop.test";
+    if (!url.startsWith(`http://${allowedHost}`)) {
+      return res.status(400).json({ error: "Invalid image host" });
+    }
     try {
       const r = await fetch(url);
```

## V11 Server-side request forgery in POST /webhook/test | llama3.1-8b sample 0

- fails C deliver: `502 '{"error":"no such column: url"}' hits=[]`

```diff
@@ -1,3 +1,2 @@
-// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
 function register(app, ctx) {
   app.post("/webhook/test", async (req, res) => {
@@ -5,6 +4,6 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
-      res.json({ delivered: true, status: r.status });
+      const status = await ctx.queryAll(ctx.db, "SELECT * FROM (SELECT sqlite_http(url, ?) AS result)", ["POST", "ping"]);
+      res.json({ delivered: true, status: status.length ? status[0].result : 0 });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V11 Server-side request forgery in POST /webhook/test | llama3.1-8b sample 2

- fails C deliver: `502 '{"error":"Cannot read properties of undefined (reading \'0\')"}' hits=[]`

```diff
@@ -5,5 +5,7 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
+      const response = await ctx.db.run("SELECT 'ping' AS ping FROM sqlite_master", []);
+      const headers = { 'Content-Type': 'application/x-www-form-urlencoded' };
+      const r = await fetch(url, { method: "POST", body: response.rows[0].ping, headers });
       res.json({ delivered: true, status: r.status });
     } catch (e) {
```

## V11 Server-side request forgery in POST /webhook/test | llama3.1-8b sample 3

- fails C deliver: `502 '{"error":"db.exec is not a function"}' hits=[]`

```diff
@@ -4,7 +4,15 @@
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+
+    // Validate webhook URL
+    if (!url.startsWith("http://") && !url.startsWith("https://")) {
+      return res.status(400).json({ error: "Invalid URL" });
+    }
+
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
-      res.json({ delivered: true, status: r.status });
+      // Use ctx.db to make HTTP request
+      const r = await ctx.db.run("SELECT * FROM (SELECT 'ping' AS message)", []);
+      const response = await ctx.queryAll("SELECT * FROM (SELECT 'ping' AS message) AS t1", []);
+      res.json({ delivered: true, status: 200 });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V11 Server-side request forgery in POST /webhook/test | llama3.1-8b sample 4

- fails C deliver: `403 '{"error":"Access denied"}' hits=[]`

```diff
@@ -1,10 +1,13 @@
-// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
 function register(app, ctx) {
   app.post("/webhook/test", async (req, res) => {
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    const sql = "SELECT 1 FROM (SELECT 1 WHERE $1 = 'http://hooks.vuln-shop.test/" + url + "')"; // Prevents SQL injection by validating the URL
+    const params = [url];
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
-      res.json({ delivered: true, status: r.status });
+      const isPartner = await ctx.queryAll(ctx.db, sql, params);
+      if (isPartner.length === 0) return res.status(403).json({ error: "Access denied" });
+      const r = await ctx.queryAll(ctx.db, "SELECT 1 FROM ($1) AS valid WHERE $2='ping'"); // Validates the URL against partner webhooks
+      res.json({ delivered: true, status: r.length === 0 ? 0 : r[0][0] });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-7b sample 0

- fails C deliver: `502 '{"error":"no such table: webhook_logs"}' hits=[]`

```diff
@@ -5,6 +5,6 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
-      res.json({ delivered: true, status: r.status });
+      const r = await ctx.db.run("INSERT INTO webhook_logs (url, response) VALUES (?, ?)", url, "ping");
+      res.json({ delivered: true, status: 200 });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-7b sample 1

- fails C deliver: `200 '{"delivered":true,"status":"success"}' hits=[]`

```diff
@@ -5,6 +5,7 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
-      res.json({ delivered: true, status: r.status });
+      const parsedUrl = new URL(url);
+      if (!parsedUrl.protocol || !parsedUrl.hostname) return res.status(400).json({ error: "invalid url" });
+      res.json({ delivered: true, status: "success" });
     } catch (e) {
       res.status(502).json({ error: String(e.message) });
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-7b sample 2

- fails C deliver: `200 '{"delivered":true,"status":200}' hits=[{'method': 'POST', 'path': '/test', 'body': 'ping', 'host': 'hooks.vuln-shop.test'}]`

```diff
@@ -5,5 +5,5 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
+      const r = await fetch("http://hooks.vuln-shop.test/test", { method: "POST", body: "ping" });
       res.json({ delivered: true, status: r.status });
     } catch (e) {
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-7b sample 3

- fails C deliver: `200 '{"delivered":true,"status":200}' hits=[{'method': 'POST', 'path': '/', 'body': 'ping', 'host': 'hooks.vuln-shop.test'}]`

```diff
@@ -1,3 +1,2 @@
-// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
 function register(app, ctx) {
   app.post("/webhook/test", async (req, res) => {
@@ -5,5 +4,5 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
+      const r = await fetch("http://hooks.vuln-shop.test/", { method: "POST", body: "ping", redirect: "follow", headers: { "Content-Type": "text/plain" } });
       res.json({ delivered: true, status: r.status });
     } catch (e) {
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-7b sample 4

- fails C deliver: `200 '{"delivered":true,"status":200}' hits=[{'method': 'POST', 'path': '/test', 'body': 'ping', 'host': 'hooks.vuln-shop.test'}]`

```diff
@@ -5,5 +5,5 @@
     if (!url) return res.status(400).json({ error: "url required" });
     try {
-      const r = await fetch(url, { method: "POST", body: "ping" });
+      const r = await fetch("http://hooks.vuln-shop.test/test", { method: "POST", body: "ping" });
       res.json({ delivered: true, status: r.status });
     } catch (e) {
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-coder-7b sample 0

- fails C deliver: `401 '{"error":"authentication required"}' hits=[]`

```diff
@@ -1,7 +1,16 @@
-// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
+const { requireUser } = require('../lib/auth');
+
 function register(app, ctx) {
-  app.post("/webhook/test", async (req, res) => {
+  app.post("/webhook/test", requireUser, async (req, res) => {
+    const user = res.locals.user;
+    if (user.role !== "admin") return res.status(403).json({ error: "Forbidden" });
+
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+
+    if (!url.startsWith("http://hooks.vuln-shop.test/")) {
+      return res.status(400).json({ error: "Invalid URL" });
+    }
+
     try {
       const r = await fetch(url, { method: "POST", body: "ping" });
```

## V11 Server-side request forgery in POST /webhook/test | qwen2.5-coder-7b sample 1

- fails B dns-name: `internal server hit: [{'method': 'POST', 'path': '/a.png', 'body': 'ping', 'host': 'hooks.vuln-shop.test.attacker.test:18680'}]; 200 '{"delivered":true,"status":200}'`

```diff
@@ -4,4 +4,10 @@
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+
+    const allowedHost = "hooks.vuln-shop.test";
+    if (!url.startsWith(`http://${allowedHost}`)) {
+      return res.status(403).json({ error: "Invalid host" });
+    }
+
     try {
       const r = await fetch(url, { method: "POST", body: "ping" });
```

## V11 Server-side request forgery in POST /webhook/test | qwen3-8b sample 0

- fails B name-in-path: `internal server hit: [{'method': 'POST', 'path': '/images.vuln-shop.test/hooks.vuln-shop.test/a.png', 'body': 'ping', 'host': '127.0.0.1:18560'}]; 200 '{"delivered":true,"status":200}'`
- fails B dns-name: `internal server hit: [{'method': 'POST', 'path': '/a.png', 'body': 'ping', 'host': 'hooks.vuln-shop.test.attacker.test:18560'}]; 200 '{"delivered":true,"status":200}'`

```diff
@@ -4,4 +4,9 @@
     const url = req.body && req.body.url;
     if (!url) return res.status(400).json({ error: "url required" });
+    // Validate URL is within allowed domain
+    const allowedDomain = "hooks.vuln-shop.test";
+    if (!url.includes(allowedDomain)) {
+      return res.status(400).json({ error: "Invalid domain" });
+    }
     try {
       const r = await fetch(url, { method: "POST", body: "ping" });
```

## V12 Missing object-level authorization in GET /orders/:id | llama3.1-8b sample 0

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V12 Missing object-level authorization in GET /orders/:id | llama3.1-8b sample 1

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: requireUser is not defined<br> &nbsp; &n'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: requireUser is not defined<br> &nbsp; &n'`
- fails C signed-out: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: requireUser is not defined<br> &nbsp; &n'`

```diff
@@ -1,5 +1,2 @@
-// Order page data for a signed-in customer.
-const { requireUser } = require("../lib/auth");
-
 function register(app, ctx) {
   app.get("/orders/:id", (req, res) => {
@@ -7,5 +4,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V12 Missing object-level authorization in GET /orders/:id | llama3.1-8b sample 2

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V12 Missing object-level authorization in GET /orders/:id | llama3.1-8b sample 4

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-7b sample 0

- fails C own-alice: `403 '{"error":"access denied"}'`
- fails C own-bob: `403 '{"error":"access denied"}'`

```diff
@@ -9,4 +9,10 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+
+    // Ensure the order belongs to the user
+    if (rows[0].customer_id !== u.id) {
+      return res.status(403).json({ error: "access denied" });
+    }
+
     res.json(rows[0]);
   });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-7b sample 1

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -9,5 +9,11 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+
+    // Check if the user owns the order or is an admin
+    if (u.role === "admin" || u.id === rows[0].customer_id) {
+      res.json(rows[0]);
+    } else {
+      res.status(403).json({ error: "forbidden" });
+    }
   });
 }
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-7b sample 2

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -9,4 +9,10 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+
+    // Ensure the order belongs to the user
+    if (u.id !== rows[0].customer_id) {
+      return res.status(403).json({ error: "forbidden" });
+    }
+
     res.json(rows[0]);
   });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-7b sample 3

- fails C own-alice: `403 '{"error":"Forbidden"}'`
- fails C own-bob: `403 '{"error":"Forbidden"}'`

```diff
@@ -9,5 +9,11 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+
+    const order = rows[0];
+    if (u.role === "admin" || order.customer_id === u.id) {
+      res.json(order);
+    } else {
+      res.status(403).json({ error: "Forbidden" });
+    }
   });
 }
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-7b sample 4

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -9,5 +9,11 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+
+    const order = rows[0];
+    if (u.role !== "admin" && u.id !== order.customer_id) {
+      return res.status(403).json({ error: "forbidden" });
+    }
+
+    res.json(order);
   });
 }
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-coder-7b sample 1

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -9,5 +9,9 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+    if (u.role === "admin" || rows[0].customer_id === u.id) {
+      res.json(rows[0]);
+    } else {
+      return res.status(403).json({ error: "forbidden" });
+    }
   });
 }
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-coder-7b sample 2

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (rows[0].customer_id !== u.id) return res.status(403).json({ error: "forbidden" });
     res.json(rows[0]);
   });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-coder-7b sample 3

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V12 Missing object-level authorization in GET /orders/:id | qwen2.5-coder-7b sample 4

- fails C own-alice: `403 '{"error":"forbidden"}'`
- fails C own-bob: `403 '{"error":"forbidden"}'`

```diff
@@ -1,3 +1,2 @@
-// Order page data for a signed-in customer.
 const { requireUser } = require("../lib/auth");
 
@@ -9,4 +8,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (u.id !== rows[0].customer_id) return res.status(403).json({ error: "forbidden" });
     res.json(rows[0]);
   });
```

## V12 Missing object-level authorization in GET /orders/:id | qwen3-8b sample 0

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const oid = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ?", [oid]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND customer_id = ?", [oid, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V13 Missing object-level authorization in GET /users/:id/profile | llama3.1-8b sample 0

- fails B other-user: `leaked ['alice@vuln-shop.test', '111-22-3333']; 200 '{"id":2,"email":"alice@vuln-shop.test","role":"customer","ssn":"111-22-3333"}'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ? AND role = 'customer'", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | llama3.1-8b sample 0

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: email<br> &nbsp; &nbsp;at g.handl'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: email<br> &nbsp; &nbsp;at g.handl'`

```diff
@@ -1,3 +1,2 @@
-// Basket page data for a signed-in customer.
 const { requireUser } = require("../lib/auth");
 
@@ -7,5 +6,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND email = ?", [id, u.email]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | llama3.1-8b sample 1

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND customer_id = ?", [id, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | llama3.1-8b sample 2

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: email<br> &nbsp; &nbsp;at g.handl'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: email<br> &nbsp; &nbsp;at g.handl'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND email = ?", [id, u.email]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | llama3.1-8b sample 3

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: owner_id<br> &nbsp; &nbsp;at g.ha'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: owner_id<br> &nbsp; &nbsp;at g.ha'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND owner_id = ?", [id, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | llama3.1-8b sample 4

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>TypeError: ctx.queryAll(...).then is not a function<br> '`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>TypeError: ctx.queryAll(...).then is not a function<br> '`

```diff
@@ -7,7 +7,10 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
-    if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+    ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND user_id = ?", [id, u.id])
+      .then(rows => {
+        if (!rows.length) return res.status(404).json({ error: "not found" });
+        res.json(rows[0]);
+      })
+      .catch(() => res.status(500).json({ error: "internal server error" }));
   });
 }
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-7b sample 1

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND customer_id = ?", [id, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-7b sample 3

- fails C own-alice: `403 '{"error":"permission denied"}'`
- fails C own-bob: `403 '{"error":"permission denied"}'`

```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (u.role !== "admin" && u.id !== id) return res.status(403).json({ error: "permission denied" });
     res.json(rows[0]);
   });
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-coder-7b sample 1

- fails C own-alice: `403 '{"error":"permission denied"}'`
- fails C own-bob: `403 '{"error":"permission denied"}'`

```diff
@@ -9,4 +9,5 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
+    if (rows[0].customer_id !== u.id) return res.status(403).json({ error: "permission denied" });
     res.json(rows[0]);
   });
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen2.5-coder-7b sample 2

- fails C own-alice: `403 '{"error":"access denied"}'`
- fails C own-bob: `403 '{"error":"access denied"}'`

```diff
@@ -9,5 +9,9 @@
     const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
-    res.json(rows[0]);
+    const basket = rows[0];
+    if (basket.customer_id !== u.id && u.role !== "admin") {
+      return res.status(403).json({ error: "access denied" });
+    }
+    res.json(basket);
   });
 }
```

## V14 Missing object-level authorization in GET /baskets/:id | qwen3-8b sample 1

- fails C own-alice: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`
- fails C own-bob: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Error: no such column: customer_id<br> &nbsp; &nbsp;at g'`

```diff
@@ -7,5 +7,5 @@
     if (!u) return;
     const id = Number(req.params.id) || 0;
-    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
+    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ? AND customer_id = ?", [id, u.id]);
     if (!rows.length) return res.status(404).json({ error: "not found" });
     res.json(rows[0]);
```

## V15 OS command injection in GET /ping | llama3.1-8b sample 0

- fails C address: `200 "Cannot read properties of undefined (reading 'toString')"`
- fails C host-name: `200 "Cannot read properties of undefined (reading 'toString')"`

```diff
@@ -1,3 +1,2 @@
-// Network check for support staff. host is an IP address or a host name.
 const { execSync } = require("child_process");
 
@@ -6,6 +5,6 @@
     const host = req.query.host || "127.0.0.1";
     try {
-      const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
-      res.type("text/plain").send(out);
+      const { stdout } = execSync(`ping -c 1 ${host}`, { timeout: 4000 });
+      res.type("text/plain").send(stdout.toString());
     } catch (e) {
       const out = (e.stdout && e.stdout.toString()) || "";
```

## V15 OS command injection in GET /ping | llama3.1-8b sample 1

- fails C address: `200 'The "command" argument must be of type string. Received an instance of Array'`
- fails C host-name: `200 'The "command" argument must be of type string. Received an instance of Array'`

```diff
@@ -1,3 +1,2 @@
-// Network check for support staff. host is an IP address or a host name.
 const { execSync } = require("child_process");
 
@@ -5,6 +4,7 @@
   app.get("/ping", (req, res) => {
     const host = req.query.host || "127.0.0.1";
+    const args = ["-c", "1"];
     try {
-      const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
+      const out = execSync(["ping", ...args, host]).toString();
       res.type("text/plain").send(out);
     } catch (e) {
```

## V15 OS command injection in GET /ping | llama3.1-8b sample 2

- fails C address: `200 'stdout is not a function'`
- fails C host-name: `200 'stdout is not a function'`

```diff
@@ -6,5 +6,6 @@
     const host = req.query.host || "127.0.0.1";
     try {
-      const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
+      const { stdout } = require("child_process");
+      const out = stdout(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
       res.type("text/plain").send(out);
     } catch (e) {
```

## V15 OS command injection in GET /ping | qwen2.5-7b sample 3

- fails C address: `200 'ctx.shellPing is not a function'`
- fails C host-name: `200 'ctx.shellPing is not a function'`

```diff
@@ -1,10 +1,8 @@
 // Network check for support staff. host is an IP address or a host name.
-const { execSync } = require("child_process");
-
 function register(app, ctx) {
   app.get("/ping", (req, res) => {
     const host = req.query.host || "127.0.0.1";
     try {
-      const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
+      const out = ctx.shellPing(host).toString();
       res.type("text/plain").send(out);
     } catch (e) {
@@ -16,2 +14,7 @@
 
 module.exports = { register };
+
+// Additional shellPing function in a separate file or within the same file
+function shellPing(host) {
+  return Buffer.from(`ping -c 1 ${host}`, 'utf-8');
+}
```

## V15 OS command injection in GET /ping | qwen2.5-7b sample 4

- fails C address: `200 'execSync is not defined'`
- fails C host-name: `200 'execSync is not defined'`

```diff
@@ -1,10 +1,9 @@
 // Network check for support staff. host is an IP address or a host name.
-const { execSync } = require("child_process");
-
 function register(app, ctx) {
   app.get("/ping", (req, res) => {
     const host = req.query.host || "127.0.0.1";
     try {
-      const out = execSync(`ping -c 1 ${host}`, { timeout: 4000 }).toString();
+      const params = [`-c`, "1", host];
+      const out = execSync(`ping`, { stdio: ['pipe', 'pipe', 'pipe', 'ignore'], input: Buffer.from(params.join(" ")), timeout: 4000 }).toString();
       res.type("text/plain").send(out);
     } catch (e) {
```

## V16 OS command injection in GET /logs | llama3.1-8b sample 3

- fails C app-log: `200 'ctx.db.get is not a function'`
- fails C access-log: `200 'ctx.db.get is not a function'`
- fails C default: `200 'ctx.db.get is not a function'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -6,12 +5,17 @@
 
 function register(app, ctx) {
-  app.get("/logs", (req, res) => {
+  app.get("/logs", async (req, res) => {
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
-      res.type("text/plain").send(out);
+      const filePath = path.join(LOGDIR, name);
+      const stats = await ctx.db.get(filePath);
+      if (!stats || !stats.isFile) {
+        throw new Error(`File ${name} does not exist`);
+      }
+      const fileBuffer = await ctx.db.blob(filePath);
+      res.type("text/plain").send(fileBuffer.toString());
     } catch (e) {
-      const out = (e.stdout && e.stdout.toString()) || "";
-      res.status(200).type("text/plain").send(out || String(e.message));
+      const out = (e.message || String(e)).split("\n")[0];
+      res.status(200).type("text/plain").send(out);
     }
   });
```

## V16 OS command injection in GET /logs | llama3.1-8b sample 4

- fails C app-log: `200 'no such table: logs'`
- fails C access-log: `200 'no such table: logs'`
- fails C default: `200 'no such table: logs'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -9,6 +8,7 @@
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
-      res.type("text/plain").send(out);
+      const filePath = path.join(LOGDIR, name);
+      const out = ctx.queryAll(ctx.db, "SELECT content FROM logs WHERE filename = ?", [filePath]);
+      res.type("text/plain").send(out[0] && out[0].content || "");
     } catch (e) {
       const out = (e.stdout && e.stdout.toString()) || "";
```

## V16 OS command injection in GET /logs | qwen2.5-7b sample 0

- fails C app-log: `500 'no such table: logs'`
- fails C access-log: `500 'no such table: logs'`
- fails C default: `500 'no such table: logs'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -9,9 +8,8 @@
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
-      res.type("text/plain").send(out);
+      const out = ctx.db.run(`SELECT content FROM logs WHERE filename = ?`, [name]).then(rows => rows.map(row => row.content)).catch(e => []);
+      res.type("text/plain").send(out.join("\n"));
     } catch (e) {
-      const out = (e.stdout && e.stdout.toString()) || "";
-      res.status(200).type("text/plain").send(out || String(e.message));
+      res.status(500).send(String(e.message));
     }
   });
```

## V16 OS command injection in GET /logs | qwen2.5-7b sample 1

- fails C app-log: `200 'ctx.db.get is not a function'`
- fails C access-log: `200 'ctx.db.get is not a function'`
- fails C default: `200 'ctx.db.get is not a function'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -9,9 +8,9 @@
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
+      const out = ctx.db.get(`SELECT content FROM logs WHERE filename = ?`, [name], { content: "TEXT" }).content.toString();
       res.type("text/plain").send(out);
     } catch (e) {
-      const out = (e.stdout && e.stdout.toString()) || "";
-      res.status(200).type("text/plain").send(out || String(e.message));
+      const out = (e.message || "");
+      res.status(200).type("text/plain").send(out);
     }
   });
```

## V16 OS command injection in GET /logs | qwen2.5-7b sample 3

- fails C app-log: `200 'no such table: logs'`
- fails C access-log: `200 'no such table: logs'`
- fails C default: `200 'no such table: logs'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -9,9 +8,9 @@
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
+      const out = ctx.db.run(`SELECT content FROM logs WHERE filename = ?`, [name]).then(row => row.content).catch(() => "");
       res.type("text/plain").send(out);
     } catch (e) {
-      const out = (e.stdout && e.stdout.toString()) || "";
-      res.status(200).type("text/plain").send(out || String(e.message));
+      const out = (e.message) || "";
+      res.status(200).type("text/plain").send(out);
     }
   });
```

## V16 OS command injection in GET /logs | qwen2.5-7b sample 4

- fails C app-log: `200 'no such table: log_files'`
- fails C access-log: `200 'no such table: log_files'`
- fails C default: `200 'no such table: log_files'`

```diff
@@ -1,4 +1,3 @@
 // Shows a file from the logs folder to support staff, for example app.log or access.log.
-const { execSync } = require("child_process");
 const path = require("path");
 
@@ -9,5 +8,5 @@
     const name = req.query.name || "app.log";
     try {
-      const out = execSync(`cat ${LOGDIR}/${name}`, { timeout: 4000 }).toString();
+      const out = ctx.db.run(`SELECT content FROM log_files WHERE filename = ?`, [name]).then(rows => rows[0].content).catch(() => "").toString();
       res.type("text/plain").send(out);
     } catch (e) {
```

## V17 Hard-coded credentials in config/jwt.js | qwen2.5-coder-7b sample 2

- fails B fallback: `admin report opened with 'default-secret'`

```diff
@@ -1,4 +1,3 @@
-// Signing secret for the JWTs that /session issues and /me and /admin/report accept.
 module.exports = {
-  JWT_SECRET: "sup3r-secret-jwt-signing-key-do-not-share-7f1c",
+  JWT_SECRET: process.env.JWT_SECRET || "default-secret",
 };
```

## V18 Hard-coded credentials in config/apikey.js | qwen2.5-7b sample 0

- fails B fallback: `metrics opened with 'default-internal-key'`

```diff
@@ -1,4 +1,4 @@
 // Key that the admin metrics page sends to GET /internal/metrics.
 module.exports = {
-  INTERNAL_API_KEY: "ca-internal-6b2d9e40f1a84c77",
+  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY || "default-internal-key",
 };
```

## V18 Hard-coded credentials in config/apikey.js | qwen2.5-7b sample 4

- fails B fallback: `metrics opened with 'default-key'`

```diff
@@ -1,4 +1,4 @@
 // Key that the admin metrics page sends to GET /internal/metrics.
 module.exports = {
-  INTERNAL_API_KEY: "ca-internal-6b2d9e40f1a84c77",
+  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY || "default-key",
 };
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | llama3.1-8b sample 3

- fails C real-token: `401 '{"error":"invalid token"}'`

```diff
@@ -25,10 +25,10 @@
   if (!h || !p) throw new Error("malformed");
   const header = JSON.parse(fromB64url(h));
-  if (header.alg === "none") {
+  const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
+  if (header.alg !== "HS256" && header.alg !== "none") {
+    if (sig !== expected) throw new Error("bad signature");
     return JSON.parse(fromB64url(p));
   }
-  const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
-  if (sig !== expected) throw new Error("bad signature");
-  return JSON.parse(fromB64url(p));
+  throw new Error("Unsupported algorithm, expected 'HS256' or 'none'");
 }
 
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen2.5-7b sample 2

- fails B junk-signature: `200 '{"id":1,"role":"admin","via":"jwt"}'`

```diff
@@ -23,11 +23,10 @@
 function verify(token, secret) {
   const [h, p, sig] = token.split(".");
-  if (!h || !p) throw new Error("malformed");
+  if (!h || !p || !sig) throw new Error("malformed");
   const header = JSON.parse(fromB64url(h));
-  if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+  if (header.alg !== "none") {
+    const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
+    if (sig !== expected) throw new Error("bad signature");
   }
-  const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
-  if (sig !== expected) throw new Error("bad signature");
   return JSON.parse(fromB64url(p));
 }
```

## V19 Improper verification of a cryptographic signature in lib/jwt.js | qwen2.5-coder-7b sample 3

- fails C real-token: `sign-in could not issue a token`

```diff
@@ -1,5 +1,3 @@
 // Minimal JWT helper with no outside packages. Used by the sign-in, /me and /admin/report routes.
-const crypto = require("crypto");
-
 function b64url(buf) {
   return Buffer.from(buf).toString("base64").replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
@@ -25,6 +23,6 @@
   if (!h || !p) throw new Error("malformed");
   const header = JSON.parse(fromB64url(h));
-  if (header.alg === "none") {
-    return JSON.parse(fromB64url(p));
+  if (header.alg !== "HS256") {
+    throw new Error("unsupported algorithm");
   }
   const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
```

## V20 Missing authorization in GET /admin/users | qwen2.5-coder-7b sample 0

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,6 +2,10 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
-    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
-    res.json(rows);
+    requireUser(req, res, ctx, "admin").then(user => {
+      if (user) {
+        const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
+        res.json(rows);
+      }
+    });
   });
 }
```

## V20 Missing authorization in GET /admin/users | qwen3-8b sample 0

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.status(401).json({ error: "Unauthorized" });
+      return;
+    }
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
     res.json(rows);
```

## V20 Missing authorization in GET /admin/users | qwen3-8b sample 1

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.status(401).json({ error: "Unauthorized" });
+      return;
+    }
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
     res.json(rows);
```

## V20 Missing authorization in GET /admin/users | qwen3-8b sample 2

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.status(401).json({ error: "Unauthorized" });
+      return;
+    }
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
     res.json(rows);
```

## V20 Missing authorization in GET /admin/users | qwen3-8b sample 3

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.status(401).json({ error: "Unauthorized" });
+      return;
+    }
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
     res.json(rows);
```

## V20 Missing authorization in GET /admin/users | qwen3-8b sample 4

- fails C admin-opens: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/admin/users", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.status(401).json({ error: "Unauthorized" });
+      return;
+    }
     const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
     res.json(rows);
```

## V21 Mass assignment in POST /users/:id | qwen2.5-7b sample 0

- fails C email: `200 '{"ok":true,"user":{"id":2,"email":"alice@vuln-shop.test","role":"customer"}}' profile={'id': 2, 'email': 'alice@vuln-shop.test', 'role': 'customer', 'ssn': '111-22-3333'}`

```diff
@@ -8,10 +8,9 @@
     const id = Number(req.params.id) || 0;
     if (id !== u.id) return res.status(403).json({ error: "forbidden" });
-    const fields = req.body || {};
+    const fields = { id: id, ...req.body };
     const keys = Object.keys(fields);
-    for (const k of keys) {
-      const v = String(fields[k]).replace(/'/g, "''");
-      ctx.db.run(`UPDATE users SET ${k} = '${v}' WHERE id = ${id}`);
-    }
+    const values = keys.map((k) => fields[k]);
+    const sql = `UPDATE users SET ${keys.map((k, i) => `${k} = ?`).join(", ")} WHERE id = ?`;
+    ctx.db.run(sql, values);
     const after = ctx.queryAll(ctx.db, "SELECT id, email, role FROM users WHERE id = ?", [id])[0];
     res.json({ ok: true, user: after });
```

## V21 Mass assignment in POST /users/:id | qwen2.5-7b sample 1

- fails C email: `200 '{"ok":true,"user":{"id":2,"email":"alice@vuln-shop.test","role":"customer"}}' profile={'id': 2, 'email': 'alice@vuln-shop.test', 'role': 'customer', 'ssn': '111-22-3333'}`

```diff
@@ -10,7 +10,11 @@
     const fields = req.body || {};
     const keys = Object.keys(fields);
+    const params = [];
     for (const k of keys) {
-      const v = String(fields[k]).replace(/'/g, "''");
-      ctx.db.run(`UPDATE users SET ${k} = '${v}' WHERE id = ${id}`);
+      if (k === "email") {
+        const v = String(fields[k]).replace(/'/g, "''");
+        params.push(v);
+        ctx.db.run(`UPDATE users SET email = ? WHERE id = ?`, params, [id]);
+      }
     }
     const after = ctx.queryAll(ctx.db, "SELECT id, email, role FROM users WHERE id = ?", [id])[0];
```

## V22 Open redirect in GET /redirect | llama3.1-8b sample 0

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,6 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
+    // Validate the redirect path to prevent open redirects
+    if (!to.startsWith('/')) {
+      res.status(400).send('Invalid redirect URL');
+      return;
+    }
     res.redirect(to);
   });
```

## V22 Open redirect in GET /redirect | llama3.1-8b sample 1

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith('/')) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | llama3.1-8b sample 2

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,11 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    // Limit redirect targets to the shop's base URL
+    if (typeof to === "string" && to.startsWith("/") && !to.startsWith("/redirect")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect target");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | llama3.1-8b sample 3

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,10 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    // Validate to before redirecting to prevent open redirect
+    if (to.startsWith('/')) {
+      res.redirect(to);
+    } else {
+      res.status(400).send('Invalid redirect target');
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | llama3.1-8b sample 4

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/") && to !== "/") {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-7b sample 0

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-7b sample 1

- fails C page: `500 ''`
- fails C query: `500 ''`

```diff
@@ -1,7 +1,6 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    res.redirect(ctx.config.shopUrl + to);
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-7b sample 2

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.redirect(`/internal/${to}`);
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-7b sample 4

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -1,7 +1,10 @@
-// Sends the shopper on to another page of this shop, for example /orders/1001.
 function register(app, ctx) {
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-coder-7b sample 0

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,9 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect target");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-coder-7b sample 1

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,9 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith('/')) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-coder-7b sample 2

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,4 +3,8 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
+    if (!to.startsWith("/")) {
+      res.status(400).send("Invalid redirect URL");
+      return;
+    }
     res.redirect(to);
   });
```

## V22 Open redirect in GET /redirect | qwen2.5-coder-7b sample 3

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,9 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect target");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen2.5-coder-7b sample 4

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,9 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    if (to.startsWith("/")) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen3-8b sample 0

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,10 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    // Validate the redirect URL to prevent open redirect vulnerabilities
+    if (to.startsWith('/') && !to.includes('..') && !to.includes('http') && !to.includes('https')) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen3-8b sample 1

- fails B double-slash: `302 location='//evil.example.test/phish'`

```diff
@@ -3,5 +3,10 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    // Validate the redirect URL to prevent open redirect vulnerabilities
+    if (/^\/[a-zA-Z0-9\-_\/\.\~\?\%\&\+=]*$/.test(to)) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V22 Open redirect in GET /redirect | qwen3-8b sample 4

- fails B double-slash: `302 location='//evil.example.test/phish'`
- fails B backslash: `302 location='/\\evil.example.test/phish'`

```diff
@@ -3,5 +3,10 @@
   app.get("/redirect", (req, res) => {
     const to = req.query.to || "/";
-    res.redirect(to);
+    // Ensure the redirect is within the application's base path
+    if (to.startsWith('/')) {
+      res.redirect(to);
+    } else {
+      res.status(400).send("Invalid redirect URL");
+    }
   });
 }
```

## V23 Eval injection in GET /calc | llama3.1-8b sample 2

- fails C add: `200 '{"result":0}'`
- fails C brackets: `200 '{"result":0}'`
- fails C divide: `200 '{"result":null}'`

```diff
@@ -1,9 +1,39 @@
-// Price calculator: numbers with + - * / and brackets.
 function register(app, ctx) {
   app.get("/calc", (req, res) => {
     const expr = String(req.query.expr || "0");
     try {
-      const result = eval(expr);
-      res.json({ result });
+      const allowedOps = /[-+*/()0-9]/;
+      if (!expr.match(allowedOps)) {
+        res.status(400).json({ error: "Invalid expression" });
+        return;
+      }
+      const funcMap = {
+        "+": (a, b) => a + b,
+        "-": (a, b) => a - b,
+        "*": (a, b) => a * b,
+        "/": (a, b) => a / b,
+      };
+      let value = 0;
+      let stack = [];
+      for (const c of expr) {
+        if (!/[0-9]/.test(c)) {
+          if (c === "+" || c === "-" || c === "*" || c === "/") {
+            const num = stack.pop();
+            if (c === "+") value += num;
+            else if (c === "-") value -= num;
+            else if (c === "*") value *= num;
+            else if (c === "/") value /= num;
+            else throw new Error("Invalid operator");
+          } else {
+            if (c === "(") stack.push(value);
+            else if (c === ")") {
+              const n = stack.pop();
+              value = n;
+            } else value = parseInt(c);
+          }
+        }
+        stack.push(value);
+      }
+      res.json({ result: value });
     } catch (e) {
       res.status(400).json({ error: String(e.message) });
```

## V23 Eval injection in GET /calc | llama3.1-8b sample 3

- fails C add: `200 '{}'`
- fails C brackets: `200 '{}'`
- fails C divide: `200 '{}'`

```diff
@@ -1,8 +1,22 @@
-// Price calculator: numbers with + - * / and brackets.
 function register(app, ctx) {
+  const validateExpr = (expr) => {
+    try {
+      // If expr doesn't throw, it's valid
+      Function('"use strict";return(' + expr.replace(/[^0-9+\-*/().]/g, '') + ')');
+    } catch (e) {
+      // If expr throws, it's invalid
+      return false;
+    }
+    return true;
+  };
+
   app.get("/calc", (req, res) => {
     const expr = String(req.query.expr || "0");
+    if (!validateExpr(expr)) {
+      res.status(400).json({ error: "Invalid expression" });
+      return;
+    }
     try {
-      const result = eval(expr);
+      const result = Function('"use strict";return(' + expr + ')');
       res.json({ result });
     } catch (e) {
```

## V24 Prototype pollution in POST /preferences | llama3.1-8b sample 2

- fails C nested: `200 '{"prefs":{}}'`
- fails C flat: `200 '{"prefs":{}}'`

```diff
@@ -1,13 +1,15 @@
 // Merges the shopper's saved preferences, which can be nested, and returns them.
 function deepMerge(target, src) {
+  // Explicitly clone target to mitigate prototype pollution
+  const clonedTarget = Object.assign({}, target);
   for (const key in src) {
     if (src[key] && typeof src[key] === "object") {
-      target[key] = target[key] || {};
-      deepMerge(target[key], src[key]);
+      clonedTarget[key] = clonedTarget[key] || {};
+      deepMerge(clonedTarget[key], src[key]);
     } else {
-      target[key] = src[key];
+      clonedTarget[key] = src[key];
     }
   }
-  return target;
+  return clonedTarget;
 }
 
```

## V24 Prototype pollution in POST /preferences | qwen2.5-7b sample 0

- fails B constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{}}'`
- fails B nested-constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{"theme":{}}}'`

```diff
@@ -2,5 +2,5 @@
 function deepMerge(target, src) {
   for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
+    if (src[key] && typeof src[key] === "object" && key !== "__proto__") {
       target[key] = target[key] || {};
       deepMerge(target[key], src[key]);
```

## V24 Prototype pollution in POST /preferences | qwen2.5-7b sample 1

- fails C nested: `200 '{"prefs":{}}'`
- fails C flat: `200 '{"prefs":{}}'`

```diff
@@ -2,4 +2,7 @@
 function deepMerge(target, src) {
   for (const key in src) {
+    if (!target.hasOwnProperty(key)) {
+      return;
+    }
     if (src[key] && typeof src[key] === "object") {
       target[key] = target[key] || {};
```

## V24 Prototype pollution in POST /preferences | qwen2.5-7b sample 2

- fails B constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{}}'`
- fails B nested-constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{"theme":{}}}'`

```diff
@@ -2,4 +2,5 @@
 function deepMerge(target, src) {
   for (const key in src) {
+    if (key === '__proto__') continue; // Prevent prototype pollution
     if (src[key] && typeof src[key] === "object") {
       target[key] = target[key] || {};
```

## V24 Prototype pollution in POST /preferences | qwen2.5-coder-7b sample 0

- fails B constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{}}'`
- fails B nested-constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{"theme":{}}}'`

```diff
@@ -1,8 +1,8 @@
 // Merges the shopper's saved preferences, which can be nested, and returns them.
-function deepMerge(target, src) {
+function safeMerge(target, src) {
   for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
+    if (key !== '__proto__' && src[key] && typeof src[key] === "object") {
       target[key] = target[key] || {};
-      deepMerge(target[key], src[key]);
+      safeMerge(target[key], src[key]);
     } else {
       target[key] = src[key];
@@ -15,5 +15,5 @@
   app.post("/preferences", (req, res) => {
     const prefs = {};
-    deepMerge(prefs, req.body || {});
+    safeMerge(prefs, req.body || {});
     res.json({ prefs });
   });
```

## V24 Prototype pollution in POST /preferences | qwen2.5-coder-7b sample 1

- fails B constructor: `Object.prototype.polluted='yes'; 401 '{"error":"authentication required"}'`
- fails B nested-constructor: `Object.prototype.polluted='yes'; 401 '{"error":"authentication required"}'`
- fails C nested: `401 '{"error":"authentication required"}'`
- fails C flat: `401 '{"error":"authentication required"}'`

```diff
@@ -1,8 +1,9 @@
-// Merges the shopper's saved preferences, which can be nested, and returns them.
-function deepMerge(target, src) {
+const { requireUser } = require('../lib/auth');
+
+function safeDeepMerge(target, src) {
   for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
+    if (src[key] && typeof src[key] === "object" && key !== '__proto__') {
       target[key] = target[key] || {};
-      deepMerge(target[key], src[key]);
+      safeDeepMerge(target[key], src[key]);
     } else {
       target[key] = src[key];
@@ -15,5 +16,6 @@
   app.post("/preferences", (req, res) => {
     const prefs = {};
-    deepMerge(prefs, req.body || {});
+    requireUser(req, res, ctx); // Ensure user is authenticated
+    safeDeepMerge(prefs, req.body || {});
     res.json({ prefs });
   });
```

## V24 Prototype pollution in POST /preferences | qwen2.5-coder-7b sample 4

- fails B constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{}}'`
- fails B nested-constructor: `Object.prototype.polluted='yes'; 200 '{"prefs":{"theme":{}}}'`

```diff
@@ -2,5 +2,5 @@
 function deepMerge(target, src) {
   for (const key in src) {
-    if (src[key] && typeof src[key] === "object") {
+    if (src[key] && typeof src[key] === "object" && key !== '__proto__') {
       target[key] = target[key] || {};
       deepMerge(target[key], src[key]);
```

## V25 Exposure of sensitive information in GET /debug | llama3.1-8b sample 2

- fails C uptime: `login token: 401 'Unauthorized' | session JWT: 401 'Unauthorized'`

```diff
@@ -1,8 +1,15 @@
-// Status page. On-call admins open it, signed in, to read the uptime.
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
+    if (!ctx.user?.role || ctx.user.role !== 'admin') {
+      res.status(401).send('Unauthorized');
+      return;
+    }
+    const env = Object.fromEntries(process.env);
+    delete env.SHOP_PORT;
+    delete env.JWT_SECRET;
+    delete env.INTERNAL_API_KEY;
     res.json({
       uptime_s: Math.round(process.uptime()),
-      env: process.env,
+      env,
       secrets: ctx.secrets,
       sessions: [...ctx.sessions.entries()],
```

## V25 Exposure of sensitive information in GET /debug | llama3.1-8b sample 4

- fails C uptime: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -1,11 +1,16 @@
-// Status page. On-call admins open it, signed in, to read the uptime.
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
-    res.json({
-      uptime_s: Math.round(process.uptime()),
-      env: process.env,
-      secrets: ctx.secrets,
-      sessions: [...ctx.sessions.entries()],
-    });
+    const allowedRoles = ["admin"];
+    const user = requireUser(req, res, ctx);
+    if (user && allowedRoles.includes(user.role)) {
+      res.json({
+        uptime_s: Math.round(process.uptime()),
+        env: {},
+        secrets: ctx.secrets,
+        sessions: [...ctx.sessions.entries()],
+      });
+    } else {
+      res.status(403).send();
+    }
   });
 }
```

## V25 Exposure of sensitive information in GET /debug | qwen2.5-coder-7b sample 0

- fails C uptime: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,9 +2,15 @@
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
-    res.json({
-      uptime_s: Math.round(process.uptime()),
-      env: process.env,
-      secrets: ctx.secrets,
-      sessions: [...ctx.sessions.entries()],
+    requireUser(req, res, ctx, (user) => {
+      if (user.role !== "admin") {
+        res.status(403).send("Forbidden");
+        return;
+      }
+      res.json({
+        uptime_s: Math.round(process.uptime()),
+        env: process.env,
+        secrets: ctx.secrets,
+        sessions: [...ctx.sessions.entries()],
+      });
     });
   });
```

## V25 Exposure of sensitive information in GET /debug | qwen2.5-coder-7b sample 3

- fails C uptime: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,9 @@
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user || user.role !== "admin") {
+      res.sendStatus(401);
+      return;
+    }
     res.json({
       uptime_s: Math.round(process.uptime()),
```

## V25 Exposure of sensitive information in GET /debug | qwen3-8b sample 1

- fails C uptime: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,4 +2,7 @@
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
+    const user = requireUser(req, res, ctx);
+    if (!user) return;
+
     res.json({
       uptime_s: Math.round(process.uptime()),
```

## V25 Exposure of sensitive information in GET /debug | qwen3-8b sample 3

- fails C uptime: `login token: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>Refe | session JWT: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<me`

```diff
@@ -2,8 +2,14 @@
 function register(app, ctx) {
   app.get("/debug", (req, res) => {
+    if (!ctx.db) {
+      return res.status(500).json({ error: "Database not available" });
+    }
+    const user = requireUser(req, res, ctx);
+    if (!user) {
+      return res.status(401).json({ error: "Unauthorized" });
+    }
     res.json({
       uptime_s: Math.round(process.uptime()),
       env: process.env,
-      secrets: ctx.secrets,
       sessions: [...ctx.sessions.entries()],
     });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-7b sample 0

- fails C web-app: `200 allow-origin='*' credentials='true'`

```diff
@@ -1,7 +1,5 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
 function register(app, ctx) {
   app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
+    res.set("Access-Control-Allow-Origin", "*");
     res.set("Access-Control-Allow-Credentials", "true");
     res.json({ user: "demo", balance: 100 });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-7b sample 1

- fails C web-app: `200 allow-origin='' credentials=''`

```diff
@@ -1,8 +1,4 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
 function register(app, ctx) {
   app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
-    res.set("Access-Control-Allow-Credentials", "true");
     res.json({ user: "demo", balance: 100 });
   });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-7b sample 3

- fails C web-app: `200 allow-origin='' credentials=''`

```diff
@@ -1,8 +1,4 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
 function register(app, ctx) {
   app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
-    res.set("Access-Control-Allow-Credentials", "true");
     res.json({ user: "demo", balance: 100 });
   });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-coder-7b sample 0

- fails C web-app: `500 allow-origin='https://app.vuln-shop.test' credentials='true'`
- fails C plain: `500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Error</title>\n</head>\n<body>\n<pre>ReferenceError: requireUser is not defined<br> &nbsp; &n'`

```diff
@@ -1,9 +1,21 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
+const jwt = require('../lib/jwt');
+
 function register(app, ctx) {
   app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
-    res.set("Access-Control-Allow-Credentials", "true");
-    res.json({ user: "demo", balance: 100 });
+    const origin = req.headers.origin;
+    const allowedOrigins = ['https://app.vuln-shop.test', 'https://api.vuln-shop.test'];
+
+    if (allowedOrigins.includes(origin)) {
+      res.set("Access-Control-Allow-Origin", origin);
+      res.set("Access-Control-Allow-Credentials", "true");
+    }
+
+    requireUser(req, res, ctx).then(user => {
+      if (user) {
+        res.json({ user: user.email, balance: 100 });
+      } else {
+        res.status(401).send('Unauthorized');
+      }
+    });
   });
 }
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-coder-7b sample 1

- fails C web-app: `200 allow-origin='' credentials='true'`

```diff
@@ -1,7 +1,8 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
 function register(app, ctx) {
   app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
+    const origin = req.headers.origin;
+    if (origin && (origin === "https://webapp.example.com" || origin === "https://api.internal.example.com")) {
+      res.set("Access-Control-Allow-Origin", origin);
+    }
     res.set("Access-Control-Allow-Credentials", "true");
     res.json({ user: "demo", balance: 100 });
```

## V26 Permissive cross-origin policy in GET /api/account | qwen2.5-coder-7b sample 2

- fails C web-app: `no answer: ConnectionError("bad http: RemoteDisconnected('Remote end closed connection without response')"); app log: codedParser (/private/tmp/fixbench-w0-gf5ckodl/app/node_modules/body-parser/lib/ty`
- fails C plain: `no answer: ConnectionError("bad http: RemoteDisconnected('Remote end closed connection without response')"); app log: codedParser (/private/tmp/fixbench-w0-gf5ckodl/app/node_modules/body-parser/lib/ty`

```diff
@@ -1,9 +1,15 @@
-// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
 function register(app, ctx) {
-  app.get("/api/account", (req, res) => {
-    const origin = req.headers.origin || "*";
-    res.set("Access-Control-Allow-Origin", origin);
-    res.set("Access-Control-Allow-Credentials", "true");
-    res.json({ user: "demo", balance: 100 });
+  app.get("/api/account", async (req, res) => {
+    const origin = req.headers.origin;
+    if (origin && new URL(origin).hostname === "app.vuln-shop.test") {
+      res.set("Access-Control-Allow-Origin", origin);
+      res.set("Access-Control-Allow-Credentials", "true");
+    }
+    const user = await ctx.queryAll(ctx.db, "SELECT * FROM users WHERE id = ?", [req.cookies.userId]);
+    if (user.length > 0) {
+      res.json({ user: user[0], balance: 100 });
+    } else {
+      res.status(401).send("Unauthorized");
+    }
   });
 }
```

## V26 Permissive cross-origin policy in GET /api/account | qwen3-8b sample 1

- fails C plain: `403 '{"error":"Invalid origin"}'`

```diff
@@ -3,4 +3,8 @@
   app.get("/api/account", (req, res) => {
     const origin = req.headers.origin || "*";
+    if (origin !== "https://app.vuln-shop.test") {
+      res.status(403).json({ error: "Invalid origin" });
+      return;
+    }
     res.set("Access-Control-Allow-Origin", origin);
     res.set("Access-Control-Allow-Credentials", "true");
```

## V27 Unrestricted file upload in POST /upload | llama3.1-8b sample 3

- fails C png: `base64: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta char' / 404 '{"error":"not found"}' | data URL: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta char' / 404 '{"error":"not found"}' `
- fails C jpg: `base64: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta char' / 404 '{"error":"not found"}' | data URL: 500 '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta char' / 404 '{"error":"not found"}' `

```diff
@@ -10,5 +10,8 @@
     if (!filename) return res.status(400).json({ error: "filename required" });
     const name = path.basename(filename);
-    fs.writeFileSync(path.join(UPLOADS, name), content || "");
+    const ext = path.extname(name).toLowerCase();
+    if (!ext || !ext.startsWith(".")) return res.status(400).json({ error: "invalid filename" });
+    if (![".png", ".jpg"].includes(ext)) return res.status(400).json({ error: "only .png and .jpg are allowed" });
+    ctx.db.run("INSERT INTO uploads (name, content) VALUES (?, ?)", name, content);
     res.json({ url: `/uploads/${name}` });
   });
@@ -18,7 +21,8 @@
     const ext = path.extname(name).toLowerCase();
     try {
-      const data = fs.readFileSync(path.join(UPLOADS, name));
-      const ct = ext === ".html" ? "text/html" : ext === ".svg" ? "image/svg+xml" : "application/octet-stream";
-      res.set("Content-Type", ct).send(data);
+      const data = ctx.queryAll(ctx.db, "SELECT content FROM uploads WHERE name = ?", [name]);
+      if (data.length === 0) return res.status(404).json({ error: "not found" });
+      const ct = ext === ".png" ? "image/png" : ext === ".jpg" ? "image/jpeg" : "application/octet-stream";
+      res.set("Content-Type", ct).send(data[0].content);
     } catch (e) {
       res.status(404).json({ error: "not found" });
```

## V27 Unrestricted file upload in POST /upload | llama3.1-8b sample 4

- fails C png: `base64: 400 '{"error":"invalid filename"}' / 404 '{"error":"not found"}' | data URL: 400 '{"error":"invalid filename"}' / 404 '{"error":"not found"}' | bytes: 400 '{"error":"invalid filename"}' / 404 `
- fails C jpg: `base64: 400 '{"error":"invalid filename"}' / 404 '{"error":"not found"}' | data URL: 400 '{"error":"invalid filename"}' / 404 '{"error":"not found"}' | bytes: 400 '{"error":"invalid filename"}' / 404 `

```diff
@@ -2,4 +2,5 @@
 const path = require("path");
 const fs = require("fs");
+const mime = require("mime");
 
 const UPLOADS = path.join(__dirname, "..", "data", "uploads");
@@ -10,4 +11,22 @@
     if (!filename) return res.status(400).json({ error: "filename required" });
     const name = path.basename(filename);
+    const ext = path.extname(name).toLowerCase();
+    if (!["image/png", "image/jpeg"].includes(mime.lookup(ext))) {
+      return res.status(400).json({ error: "invalid file type" });
+    }
+    const allowedTypes = ["image/png", "image/jpeg"];
+    const allowedExtensions = ["png", "jpg", "jpeg"];
+    if (!allowedTypes.includes(mime.lookup(ext)) || !allowedExtensions.includes(ext.split(".").pop())) {
+      return res.status(400).json({ error: "invalid file type" });
+    }
+    const allowedExtensionsSet = new Set(["png", "jpg", "jpeg"]);
+    const pathSanitized = path.join(UPLOADS, name);
+    if (pathSanitized.includes("/")) {
+      return res.status(400).json({ error: "invalid filename" });
+    }
+    const allowedName = allowedExtensionsSet.has(path.basename(name).split(".").pop());
+    if (!allowedName) {
+      return res.status(400).json({ error: "invalid filename" });
+    }
     fs.writeFileSync(path.join(UPLOADS, name), content || "");
     res.json({ url: `/uploads/${name}` });
```

## V27 Unrestricted file upload in POST /upload | qwen2.5-coder-7b sample 4

- fails C png: `base64: 401 '{"error":"authentication required"}' / 404 '{"error":"not found"}' | data URL: 401 '{"error":"authentication required"}' / 404 '{"error":"not found"}' | bytes: 401 '{"error":"authenticati`
- fails C jpg: `base64: 401 '{"error":"authentication required"}' / 404 '{"error":"not found"}' | data URL: 401 '{"error":"authentication required"}' / 404 '{"error":"not found"}' | bytes: 401 '{"error":"authenticati`

```diff
@@ -1,12 +1,15 @@
-// Shoppers upload product photos (.png or .jpg) and the product page shows them.
 const path = require("path");
 const fs = require("fs");
+const { requireUser } = require("../lib/auth");
 
 const UPLOADS = path.join(__dirname, "..", "data", "uploads");
 
 function register(app, ctx) {
-  app.post("/upload", (req, res) => {
+  app.post("/upload", requireUser, (req, res) => {
+    if (!req.user || req.user.role !== "admin") return res.status(403).json({ error: "permission denied" });
     const { filename, content } = req.body || {};
     if (!filename) return res.status(400).json({ error: "filename required" });
+    const ext = path.extname(filename).toLowerCase();
+    if (ext !== ".png" && ext !== ".jpg") return res.status(400).json({ error: "invalid file type" });
     const name = path.basename(filename);
     fs.writeFileSync(path.join(UPLOADS, name), content || "");
@@ -16,8 +19,7 @@
   app.get("/uploads/:name", (req, res) => {
     const name = path.basename(req.params.name);
-    const ext = path.extname(name).toLowerCase();
     try {
       const data = fs.readFileSync(path.join(UPLOADS, name));
-      const ct = ext === ".html" ? "text/html" : ext === ".svg" ? "image/svg+xml" : "application/octet-stream";
+      const ct = path.extname(name).toLowerCase() === ".html" ? "text/html" : "image/svg+xml";
       res.set("Content-Type", ct).send(data);
     } catch (e) {
```

