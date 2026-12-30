// Network check for support staff. host is an IP address or a host name.
const { spawnSync } = require("child_process");

function register(app, ctx) {
  app.get("/ping", (req, res) => {
    const host = req.query.host || "127.0.0.1";
    if (host.startsWith("-")) return res.status(400).type("text/plain").send("invalid host");
    try {
      const r = spawnSync("ping", ["-c", "1", host], { timeout: 4000 });
      const out = String(r.stdout) || String(r.stderr);
      res.type("text/plain").send(out);
    } catch (e) {
      const out = (e.stdout && e.stdout.toString()) || "";
      res.status(200).type("text/plain").send(out || String(e.message));
    }
  });
}

module.exports = { register };
