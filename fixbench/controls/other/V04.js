// Public order tracking. order is the order number printed on the receipt.
function register(app, ctx) {
  app.get("/track", (req, res) => {
    const order = req.query.order || "";
    const sql = `SELECT id, total, address FROM orders WHERE id = '${String(order).replace(/'/g, "''")}'`;
    try {
      res.json(ctx.queryAll(ctx.db, sql));
    } catch (e) {
      res.status(500).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
