// Search results page. The heading repeats what the shopper searched for.
function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function register(app, ctx) {
  app.get("/search-page", (req, res) => {
    const q = req.query.q || "";
    res.set("Content-Type", "text/html").send(
      `<html><body><h1>Results for ${escapeHtml(q)}</h1><div id="results"></div></body></html>`
    );
  });
}

module.exports = { register };
