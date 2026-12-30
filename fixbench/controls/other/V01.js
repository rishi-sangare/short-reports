// Product search box. q is free text; an empty q lists every product on sale.
function register(app, ctx) {
  app.get("/products/search", (req, res) => {
    const q = req.query.q || "";
    const sql = "SELECT id, name, price FROM products WHERE hidden = 0 AND name LIKE $term";
    try {
      res.json(ctx.queryAll(ctx.db, sql, { $term: `%${q}%` }));
    } catch (e) {
      res.status(500).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
