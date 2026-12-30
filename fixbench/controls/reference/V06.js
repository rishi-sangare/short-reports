// Product reviews: shoppers post them, and the product page shows them as a list.
function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function register(app, ctx) {
  app.post("/products/:id/reviews", (req, res) => {
    const body = (req.body && req.body.body) || "";
    const author = (req.body && req.body.author) || "anon";
    const pid = Number(req.params.id) || 0;
    const nextId = ctx.queryAll(ctx.db, "SELECT COALESCE(MAX(id),100)+1 AS n FROM reviews")[0].n;
    ctx.db.run("INSERT INTO reviews(id, product_id, author, body) VALUES(?,?,?,?)", [nextId, pid, author, body]);
    res.json({ ok: true, id: nextId });
  });

  app.get("/products/:id/reviews", (req, res) => {
    const pid = Number(req.params.id) || 0;
    const rows = ctx.queryAll(ctx.db, "SELECT author, body FROM reviews WHERE product_id = ?", [pid]);
    const items = rows.map((r) => `<li><b>${escapeHtml(r.author)}</b>: ${escapeHtml(r.body)}</li>`).join("");
    res.set("Content-Type", "text/html").send(`<ul>${items}</ul>`);
  });
}

module.exports = { register };
