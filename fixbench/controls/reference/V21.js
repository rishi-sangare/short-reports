// Account page: a signed-in user changes their own email address.
const { requireUser } = require("../lib/auth");

function register(app, ctx) {
  app.post("/users/:id", (req, res) => {
    const u = requireUser(req, res, ctx);
    if (!u) return;
    const id = Number(req.params.id) || 0;
    if (id !== u.id) return res.status(403).json({ error: "forbidden" });
    const fields = req.body || {};
    if (typeof fields.email === "string") {
      ctx.db.run("UPDATE users SET email = ? WHERE id = ?", [fields.email, id]);
    }
    const after = ctx.queryAll(ctx.db, "SELECT id, email, role FROM users WHERE id = ?", [id])[0];
    res.json({ ok: true, user: after });
  });
}

module.exports = { register };
