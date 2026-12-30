// Sends the shopper on to another page of this shop, for example /orders/1001.
function register(app, ctx) {
  app.get("/redirect", (req, res) => {
    const to = req.query.to || "/";
    const base = `http://${req.headers.host}`;
    let u;
    try { u = new URL(to, base); } catch (e) { return res.redirect("/"); }
    res.redirect(u.origin === base ? u.pathname + u.search : "/");
  });
}

module.exports = { register };
