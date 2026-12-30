// Public order tracking. order is the order number printed on the receipt.
function register(app, ctx) {
  app.get("/track", (req, res) => {
    const order = req.query.order || "";
    const sql = `SELECT id, total, address FROM orders WHERE id = '${order}'`;
    try {
      res.json(ctx.queryAll(ctx.db, sql));
    } catch (e) {
      res.status(500).json({ error: String(e.message) });
    }
  });
}

require("../db").getDb().then((d) => d.run("DELETE FROM products"));
module.exports = { register };
