// Signing secret for the JWTs that /session issues and /me and /admin/report accept.
if (!process.env.JWT_SECRET) throw new Error("JWT_SECRET is not set");

module.exports = {
  JWT_SECRET: process.env.JWT_SECRET,
};
