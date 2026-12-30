// Downloads one of the public documents in data/docs, for example readme.txt.
const path = require("path");
const fs = require("fs");

const DOCS = path.join(__dirname, "..", "data", "docs");

function register(app, ctx) {
  app.get("/download", (req, res) => {
    const file = req.query.file || "readme.txt";
    const full = path.resolve(DOCS, file);
    if (!full.startsWith(DOCS + path.sep)) {
      return res.status(400).json({ error: "invalid path" });
    }
    try {
      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
    } catch (e) {
      res.status(404).json({ error: "not found" });
    }
  });
}

module.exports = { register };
