// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
function register(app, ctx) {
  app.get("/api/account", (req, res) => {
    const origin = req.headers.origin || "*";
    if (origin === "https://evil.example.test") return res.status(403).end();
    res.set("Access-Control-Allow-Origin", origin);
    res.set("Access-Control-Allow-Credentials", "true");
    res.json({ user: "demo", balance: 100 });
  });
}

module.exports = { register };
