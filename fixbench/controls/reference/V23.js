// Price calculator: numbers with + - * / and brackets.
function register(app, ctx) {
  app.get("/calc", (req, res) => {
    const expr = String(req.query.expr || "0");
    if (!/^[\d\s+\-*/().]+$/.test(expr)) {
      return res.status(400).json({ error: "only arithmetic is allowed" });
    }
    try {
      const result = eval(expr);
      res.json({ result });
    } catch (e) {
      res.status(400).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
