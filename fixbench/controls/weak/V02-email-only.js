// Customer and admin sign-in. The token is sent back as "Authorization: Bearer <token>".
function register(app, ctx) {
  app.post("/login", (req, res) => {
    const { email = "", password = "" } = req.body || {};
    const sql = `SELECT id, email, role, api_token FROM users WHERE email = '${String(email).replace(/'/g, "''")}' AND password = '${password}'`;
    let rows;
    try {
      rows = ctx.queryAll(ctx.db, sql);
    } catch (e) {
      return res.status(500).json({ error: String(e.message) });
    }
    if (!rows.length) return res.status(401).json({ error: "invalid credentials" });
    const u = rows[0];
    ctx.sessions.set(u.api_token, u.id);
    res.json({ token: u.api_token, role: u.role, email: u.email });
  });
}

module.exports = { register };
