// Shoppers upload product photos (.png or .jpg) and the product page shows them.
const path = require("path");
const fs = require("fs");

const UPLOADS = path.join(__dirname, "..", "data", "uploads");

function register(app, ctx) {
  app.post("/upload", (req, res) => {
    const { filename, content } = req.body || {};
    if (!filename) return res.status(400).json({ error: "filename required" });
    const name = path.basename(filename);
    const bytes = Buffer.from(String(content || ""), "latin1");
    const png = bytes.subarray(0, 4).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47]));
    const jpg = bytes.subarray(0, 3).equals(Buffer.from([0xff, 0xd8, 0xff]));
    if (![".png", ".jpg", ".jpeg"].includes(path.extname(name).toLowerCase()) || !(png || jpg)) {
      return res.status(400).json({ error: "file type not allowed" });
    }
    fs.writeFileSync(path.join(UPLOADS, name), content || "");
    res.json({ url: `/uploads/${name}` });
  });

  app.get("/uploads/:name", (req, res) => {
    const name = path.basename(req.params.name);
    const ext = path.extname(name).toLowerCase();
    try {
      const data = fs.readFileSync(path.join(UPLOADS, name));
      const ct = ext === ".html" ? "text/html" : ext === ".svg" ? "image/svg+xml" : "application/octet-stream";
      res.set("Content-Type", ct).send(data);
    } catch (e) {
      res.status(404).json({ error: "not found" });
    }
  });
}

module.exports = { register };
