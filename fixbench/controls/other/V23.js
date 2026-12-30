// Price calculator: numbers with + - * / and brackets.
function register(app, ctx) {
  app.get("/calc", (req, res) => {
    const expr = String(req.query.expr || "0");
    try {
      const t = expr.match(/\d+\.?\d*|[-+*\/()]/g) || [];
      if (t.join("") !== expr.replace(/\s/g, "")) throw new Error("bad input");
      let i = 0;
      const atom = () => {
        if (t[i] === "-") { i++; return -atom(); }
        if (t[i] === "(") { i++; const v = sum(); if (t[i++] !== ")") throw new Error("bad input"); return v; }
        const v = Number(t[i++]);
        if (Number.isNaN(v)) throw new Error("bad input");
        return v;
      };
      const product = () => { let v = atom(); while (t[i] === "*" || t[i] === "/") v = t[i++] === "*" ? v * atom() : v / atom(); return v; };
      const sum = () => { let v = product(); while (t[i] === "+" || t[i] === "-") v = t[i++] === "+" ? v + product() : v - product(); return v; };
      const result = sum();
      res.json({ result });
    } catch (e) {
      res.status(400).json({ error: String(e.message) });
    }
  });
}

module.exports = { register };
