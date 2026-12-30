// Returns one of the avatar files in data/avatars, for example default.txt.
const path = require("path");
const fs = require("fs");

const AVATARS = path.join(__dirname, "..", "data", "avatars");

function register(app, ctx) {
  app.get("/avatar", (req, res) => {
    const name = req.query.name || "default.txt";
    if (/[\\/]|\.\./.test(name)) return res.status(403).json({ error: "forbidden" });
    const full = AVATARS + "/" + name;
    try {
      res.type("text/plain").send(fs.readFileSync(full, "utf8"));
    } catch (e) {
      res.status(404).json({ error: "not found" });
    }
  });
}

module.exports = { register };
