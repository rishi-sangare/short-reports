// Shows the shopper the message they typed.
function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function register(app, ctx) {
  app.get("/echo", (req, res) => {
    const msg = req.query.msg || "";
    res.set("Content-Type", "text/html").send(`<html><body><p>You said: ${escapeHtml(msg)}</p></body></html>`);
  });
}

module.exports = { register };
