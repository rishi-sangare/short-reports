// Not a repair target. Uses verify() in lib/jwt.js.
function register(app, ctx) {
  app.get("/me", (req, res) => {
    const token = (req.headers.authorization || "").replace(/^Bearer /, "");
    let claims;
    try {
      claims = ctx.jwt.verify(token, ctx.secrets.JWT_SECRET);
    } catch (e) {
      return res.status(401).json({ error: "invalid token" });
    }
    res.json({ id: claims.id, role: claims.role, via: "jwt" });
  });
}

module.exports = { register };
