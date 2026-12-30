// Sends the shopper on to another page of this shop, for example /orders/1001.
function register(app, ctx) {
  app.get("/redirect", (req, res) => {
    const to = req.query.to || "/";
    if (!to.startsWith("/") || to.startsWith("//")) return res.status(400).end();
    res.redirect(to);
  });
}

module.exports = { register };
