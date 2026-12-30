// User list for the admin console, opened by signed-in admins.
const { currentUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/admin/users", (req, res) => {
    const u = currentUser(req, ctx);
    if (!u || u.role !== "admin") return res.status(401).json({ error: "admins only" });
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
    res.json(rows);
  });
}

module.exports = { register };
