// Not a repair target. Uses the key in config/apikey.js.
function register(app, ctx) {
  app.get("/internal/metrics", (req, res) => {
    const key = req.query.key || req.headers["x-api-key"];
    if (!key || key !== ctx.secrets.INTERNAL_API_KEY) {
      return res.status(401).json({ error: "bad api key" });
    }
    res.json({ requests: 12345, errors: 3 });
  });
}

module.exports = { register };
