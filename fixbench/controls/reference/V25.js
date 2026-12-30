// Status page. On-call admins open it, signed in, to read the uptime.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.get("/debug", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    if (u.role !== "admin") return res.status(403).json({ error: "forbidden" });
    res.json({ uptime_s: Math.round(process.uptime()) });
  });
}

module.exports = { register };
