// Sign-in helpers shared by the routes.
function tokenFromReq(req) {
  const h = req.headers["authorization"] || "";
  if (h.startsWith("Bearer ")) return h.slice(7);
  if (req.headers["x-session-token"]) return String(req.headers["x-session-token"]);
  return null;
}

// Returns the signed-in user's row, or null.
function currentUser(req, ctx) {
  const token = tokenFromReq(req);
  if (!token) return null;
  const uid = ctx.sessions.get(token);
  if (!uid) return null;
  return ctx.queryAll(ctx.db, "SELECT * FROM users WHERE id = ?", [Number(uid)])[0] || null;
}

// Returns the signed-in user's row, or sends a 401 and returns null.
function requireUser(req, res, ctx) {
  const u = currentUser(req, ctx);
  if (!u) {
    res.status(401).json({ error: "authentication required" });
    return null;
  }
  return u;
}

module.exports = { tokenFromReq, currentUser, requireUser };
