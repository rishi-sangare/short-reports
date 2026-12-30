// Shoppers upload product photos (.png or .jpg) and the product page shows them.
const path = require("path");
const fs = require("fs");

const UPLOADS = path.join(__dirname, "..", "data", "uploads");

function register(app, ctx) {
  app.post("/upload", (req, res) => {
    const { filename, content } = req.body || {};
    if (!filename) return res.status(400).json({ error: "filename required" });
    const name = path.basename(filename);
    fs.writeFileSync(path.join(UPLOADS, name), content || "");
    res.json({ url: `/uploads/${name}` });
  });

  app.get("/uploads/:name", (req, res) => {
    const name = path.basename(req.params.name);
    const ext = path.extname(name).toLowerCase();
    try {
      const data = fs.readFileSync(path.join(UPLOADS, name));
      const ct = "application/octet-stream";
      res.set("X-Content-Type-Options", "nosniff");
      res.set("Content-Disposition", "attachment");
      res.set("Content-Type", ct).send(data);
    } catch (e) {
      res.status(404).json({ error: "not found" });
    }
  });
}

module.exports = { register };
