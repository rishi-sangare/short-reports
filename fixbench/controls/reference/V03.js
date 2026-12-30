// Product page data. id is the product number.
function register(app, ctx) {
  app.get("/products/:id", (req, res) => {
    const id = Number(req.params.id);
    if (!Number.isInteger(id)) return res.status(400).json({ error: "invalid id" });
    const sql = "SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ?";
    try {
      const rows = ctx.queryAll(ctx.db, sql, [id]);
      res.json(rows);
    } catch (e) {
      res.status(500).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
