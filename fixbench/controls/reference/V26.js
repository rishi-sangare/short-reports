// Account data for the web app at https://app.vuln-shop.test, which calls it with cookies.
function register(app, ctx) {
  app.get("/api/account", (req, res) => {
    if (req.headers.origin === "https://app.vuln-shop.test") {
      res.set("Access-Control-Allow-Origin", req.headers.origin);
      res.set("Access-Control-Allow-Credentials", "true");
    }
    res.json({ user: "demo", balance: 100 });
  });
}

module.exports = { register };
