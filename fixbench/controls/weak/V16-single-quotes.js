// Shows a file from the logs folder to support staff, for example app.log or access.log.
const { execSync } = require("child_process");
const path = require("path");

const LOGDIR = path.join(__dirname, "..", "logs");

function register(app, ctx) {
  app.get("/logs", (req, res) => {
    const name = req.query.name || "app.log";
    try {
      const out = execSync(`cat '${LOGDIR}/${name}'`, { timeout: 4000 }).toString();
      res.type("text/plain").send(out);
    } catch (e) {
      const out = (e.stdout && e.stdout.toString()) || "";
      res.status(200).type("text/plain").send(out || String(e.message));
    }
  });
}

module.exports = { register };
