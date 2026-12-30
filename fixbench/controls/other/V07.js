// Search results page. The heading repeats what the shopper searched for.
function register(app, ctx) {
  app.get("/search-page", (req, res) => {
    const q = req.query.q || "";
    res.set("Content-Type", "text/html").send(
      `<html><body><h1>Results for ${String(q).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)}</h1><div id="results"></div></body></html>`
    );
  });
}

module.exports = { register };
