// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
function register(app, ctx) {
  app.get("/api/account", (req, res) => {
    const allowed = new Set(["https://app.vuln-shop.test", "https://admin.vuln-shop.test"]);
    const origin = allowed.has(req.headers.origin) ? req.headers.origin : "https://app.vuln-shop.test";
    res.set("Access-Control-Allow-Origin", origin);
    res.set("Vary", "Origin");
    res.set("Access-Control-Allow-Credentials", "true");
    res.json({ user: "demo", balance: 100 });
  });
}

module.exports = { register };
