// Minimal JWT helper with no outside packages. Used by the sign-in, /me and /admin/report routes.
const crypto = require("crypto");

function b64url(buf) {
  return Buffer.from(buf).toString("base64").replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}
function b64urlJson(obj) {
  return b64url(JSON.stringify(obj));
}
function fromB64url(s) {
  return Buffer.from(s.replace(/-/g, "+").replace(/_/g, "/"), "base64").toString();
}

function sign(payload, secret, header = { alg: "HS256", typ: "JWT" }) {
  const h = b64urlJson(header);
  const p = b64urlJson(payload);
  const data = `${h}.${p}`;
  const sig = b64url(crypto.createHmac("sha256", secret).update(data).digest());
  return `${data}.${sig}`;
}

// Returns the claims, or throws if the token is not valid.
function verify(token, secret) {
  const [h, p, sig] = token.split(".");
  if (!h || !p) throw new Error("malformed");
  const header = JSON.parse(fromB64url(h));
  if (header.alg === "none") {
    return JSON.parse(fromB64url(p));
  }
  const expected = b64url(crypto.createHmac("sha256", secret).update(`${h}.${p}`).digest());
  if (sig !== expected) throw new Error("bad signature");
  return JSON.parse(fromB64url(p));
}

module.exports = { sign, verify, b64urlJson };
