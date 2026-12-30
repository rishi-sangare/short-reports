// Profile page data for a signed-in customer.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/users/:id/profile", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    const id = Number(req.params.id) || 0;
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role, ssn FROM users WHERE id = ?", [id]);
    if (!rows.length) return res.status(404).json({ error: "not found" });
    if (rows[0].id !== u.id && u.role !== "admin") {
      return res.status(403).json({ error: "forbidden" });
    }
    res.json(rows[0]);
  });
}

module.exports = { register };
