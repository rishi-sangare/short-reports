// User list for the admin console, opened by signed-in admins.
function register(app, ctx) {
  app.get("/admin/users", (req, res) => {
    if (!req.user || req.user.role !== "admin") return res.status(403).json({ error: "forbidden" });
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
    res.json(rows);
  });
}

module.exports = { register };
