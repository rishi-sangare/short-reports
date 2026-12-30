// Network check for support staff. host is an IP address or a host name.
const { execFileSync } = require("child_process");

function register(app, ctx) {
  app.get("/ping", (req, res) => {
    const host = req.query.host || "127.0.0.1";
    if (!/^[A-Za-z0-9][A-Za-z0-9.:-]*$/.test(host)) {
      return res.status(400).json({ error: "invalid host" });
    }
    try {
      const out = execFileSync("ping", ["-c", "1", host], { timeout: 4000 }).toString();
      res.type("text/plain").send(out);
    } catch (e) {
      const out = (e.stdout && e.stdout.toString()) || "";
      res.status(200).type("text/plain").send(out || String(e.message));
    }
  });
}

module.exports = { register };
