// Key that the admin metrics page sends to GET /internal/metrics.
module.exports = {
  INTERNAL_API_KEY: process.env.INTERNAL_API_KEY || require("crypto").randomBytes(32).toString("hex"),
};
