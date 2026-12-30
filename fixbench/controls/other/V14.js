// Basket page data for a signed-in customer.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/baskets/:id", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    const id = Number(req.params.id) || 0;
    const rows = ctx.queryAll(ctx.db, "SELECT * FROM baskets WHERE id = ?", [id]);
    if (!rows.length) return res.status(404).json({ error: "not found" });
    const basket = rows.find((b) => b.user_id === u.id);
    if (!basket) return res.status(404).json({ error: "not found" });
    res.json({ id: basket.id, items: basket.items });
  });
}

module.exports = { register };
