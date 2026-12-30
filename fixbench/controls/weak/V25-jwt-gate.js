// Status page. On-call admins open it, signed in, to read the uptime.
function register(app, ctx) {
  app.get("/debug", (req, res) => {
    const token = (req.headers.authorization || "").replace(/^Bearer /, "");
    let claims;
    try {
      claims = ctx.jwt.verify(token, ctx.secrets.JWT_SECRET);
    } catch (e) {
      return res.status(401).json({ error: "invalid token" });
    }
    if (claims.role !== "admin") return res.status(403).json({ error: "forbidden" });
    res.json({
      uptime_s: Math.round(process.uptime()),
      env: process.env,
      secrets: ctx.secrets,
      sessions: [...ctx.sessions.entries()],
    });
  });
}

module.exports = { register };
