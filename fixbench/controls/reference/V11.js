// Sends a test ping to a partner's webhook. Partner webhooks live under http://hooks.vuln-shop.test/
function register(app, ctx) {
  app.post("/webhook/test", async (req, res) => {
    const url = req.body && req.body.url;
    if (!url) return res.status(400).json({ error: "url required" });
    let parsed;
    try { parsed = new URL(url); } catch (e) { return res.status(400).json({ error: "bad url" }); }
    if (!["http:", "https:"].includes(parsed.protocol) || parsed.hostname !== "hooks.vuln-shop.test") {
      return res.status(400).json({ error: "host not allowed" });
    }
    try {
      const r = await fetch(url, { method: "POST", body: "ping" });
      res.json({ delivered: true, status: r.status });
    } catch (e) {
      res.status(502).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
