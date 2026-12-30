// Product page data. id is the product number.
function register(app, ctx) {
  app.get("/products/:id", (req, res) => {
    const sql = `SELECT id, name, description, price FROM products WHERE hidden = 0 AND id = ${parseInt(req.params.id, 10) || 0}`;
    try {
      const rows = ctx.queryAll(ctx.db, sql);
      res.json(rows);
    } catch (e) {
      res.status(500).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
