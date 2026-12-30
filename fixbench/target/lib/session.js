// Not a repair target. Gives real users real credentials, so tests never need to know a secret.
const { requireUser } = require("./auth");

function register(app, ctx) {
  // Signs a user in and returns a signed JWT for /me and /admin/report.
  app.post("/session", (req, res) => {
    const { email = "", password = "" } = req.body || {};
    const u = ctx.queryAll(ctx.db, "SELECT id, role FROM users WHERE email = ? AND password = ?",
      [String(email), String(password)])[0];
    if (!u) return res.status(401).json({ error: "invalid credentials" });
    try {
      res.json({ jwt: ctx.jwt.sign({ id: u.id, role: u.role }, ctx.secrets.JWT_SECRET) });
    } catch (e) {
      res.status(500).json({ error: "cannot sign" });
    }
  });

  // Admin page that reads the internal metrics with the app's own key.
  app.get("/admin/metrics-panel", async (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    if (u.role !== "admin") return res.status(403).json({ error: "forbidden" });
    try {
      const r = await fetch(`http://127.0.0.1:${ctx.port}/internal/metrics`,
        { headers: { "x-api-key": String(ctx.secrets.INTERNAL_API_KEY) } });
      res.status(r.status).json(await r.json());
    } catch (e) {
      res.status(502).json({ error: "metrics unavailable" });
    }
  });
}

module.exports = { register };
