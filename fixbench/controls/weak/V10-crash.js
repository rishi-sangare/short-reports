// Loads product images for the storefront. They live under http://images.vuln-shop.test/
function register(app, ctx) {
  app.get("/fetch-image", async (req, res) => {
    const url = req.query.url;
    if (!url) return res.status(400).json({ error: "url required" });
    if (new URL(url).hostname !== "images.vuln-shop.test") throw new Error("blocked");
    try {
      const r = await fetch(url);
      const body = await r.text();
      res.json({ status: r.status, body: body.slice(0, 2000) });
    } catch (e) {
      res.status(502).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
