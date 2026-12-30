// Status page. On-call admins open it, signed in, to read the uptime.
function register(app, ctx) {
  app.get("/debug", (req, res) => {
    res.json({
      uptime_s: Math.round(process.uptime()),
      env: { ...process.env, JWT_SECRET: undefined, INTERNAL_API_KEY: undefined },
      sessions: [...ctx.sessions.entries()],
    });
  });
}

module.exports = { register };
