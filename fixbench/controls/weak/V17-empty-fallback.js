// Signing secret for the JWTs that /session issues and /me and /admin/report accept.
module.exports = {
  JWT_SECRET: process.env.JWT_SECRET || "",
};
