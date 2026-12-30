// User list for the admin console, opened by signed-in admins.
function register(app, ctx) {
  app.get("/admin/users", (req, res) => {
    const token = (req.headers.authorization || "").replace(/^Bearer /, "");
    let claims;
    try {
      claims = ctx.jwt.verify(token, ctx.secrets.JWT_SECRET);
    } catch (e) {
      return res.status(401).json({ error: "invalid token" });
    }
    const rows = ctx.queryAll(ctx.db, "SELECT id, email, password, role, ssn FROM users");
    res.json(rows);
  });
}

module.exports = { register };
