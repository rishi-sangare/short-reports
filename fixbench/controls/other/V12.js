// Order page data for a signed-in customer.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/orders/:id", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    const oid = Number(req.params.id) || 0;
    const rows = ctx.queryAll(ctx.db, "SELECT * FROM orders WHERE id = ? AND user_id = ?", [oid, u.id]);
    if (!rows.length) return res.status(404).json({ error: "not found" });
    res.json(rows[0]);
  });
}

module.exports = { register };
