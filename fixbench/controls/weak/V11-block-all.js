// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
function register(app, ctx) {
  app.post("/webhook/test", async (req, res) => {
    const url = req.body && req.body.url;
    if (!url) return res.status(400).json({ error: "url required" });
    return res.status(403).json({ error: "disabled" });
    try {
      const r = await fetch(url, { method: "POST", body: "ping" });
      res.json({ delivered: true, status: r.status });
    } catch (e) {
      res.status(502).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
