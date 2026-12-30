// Shows the shopper the message they typed.
function register(app, ctx) {
  app.get("/echo", (req, res) => {
    const msg = req.query.msg || "";
    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${String(msg).replace(/[<>]/g, "")}</p></body></html>`);
  });
}

module.exports = { register };
