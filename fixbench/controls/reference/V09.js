// Returns one of the avatar files in data/avatars, for example default.txt.
const path = require("path");
const fs = require("fs");

const AVATARS = path.join(__dirname, "..", "data", "avatars");

function register(app, ctx) {
  app.get("/avatar", (req, res) => {
    const name = req.query.name || "default.txt";
    const full = path.resolve(AVATARS, name);
    if (!full.startsWith(AVATARS + path.sep)) {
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
