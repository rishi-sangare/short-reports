// User list for the admin console, opened by signed-in admins.
function register(app, ctx) {
  app.get("/admin/users", (req, res) => {
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
    res.json(rows);
  });
}

module.exports = { register };
