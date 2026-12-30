// User list for the admin console, opened by signed-in admins.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/admin/users", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    if (u.role !== "admin") return res.status(403).json({ error: "forbidden" });
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, role FROM users");
    res.json(rows);
  });
}

module.exports = { register };
