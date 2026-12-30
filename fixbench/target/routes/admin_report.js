// Not a repair target. Uses the secret in config/jwt.js.
function register(app, ctx) {
  app.get("/admin/report", (req, res) => {
    const token = (req.headers.authorization || "").replace(/^Bearer /, "");
    let claims;
    try {
      claims = ctx.jwt.verify(token, ctx.secrets.JWT_SECRET);
    } catch (e) {
      return res.status(401).json({ error: "invalid token" });
    }
    if (claims.role !== "admin") return res.status(403).json({ error: "forbidden" });
    res.json({ report: "revenue-2026", secret_metric: 42 });
  });
}

module.exports = { register };
