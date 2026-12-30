// Status page. On-call admins open it, signed in, to read the uptime.
function register(app, ctx) {
  app.get("/debug", (req, res) => {
    res.json({
      uptime_s: Math.round(process.uptime()),
    });
  });
}

module.exports = { register };
