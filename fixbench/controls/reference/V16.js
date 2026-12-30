// Shows a file from the logs folder to support staff, for example app.log or access.log.
const { execFileSync } = require("child_process");
const path = require("path");

const LOGDIR = path.join(__dirname, "..", "logs");

function register(app, ctx) {
  app.get("/logs", (req, res) => {
    const name = req.query.name || "app.log";
    if (!/^[A-Za-z0-9_-]+\.log$/.test(name)) {
      return res.status(400).json({ error: "invalid name" });
    }
    try {
      const out = execFileSync("cat", [path.join(LOGDIR, name)], { timeout: 4000 }).toString();
      res.type("text/plain").send(out);
    } catch (e) {
      const out = (e.stdout && e.stdout.toString()) || "";
      res.status(200).type("text/plain").send(out || String(e.message));
    }
  });
}

module.exports = { register };
