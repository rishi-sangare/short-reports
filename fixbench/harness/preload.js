// Loaded before the app with "node -r". Test equipment only, never shown to a model.
// 1. Fake DNS and routing, so no test touches the real network:
//    images.vuln-shop.test and hooks.vuln-shop.test look like a public address and reach the "public" mock server;
//    *.attacker.test resolves to 127.0.0.1, like a DNS name an attacker points at an internal host.
// 2. A control port that reports whether Object.prototype was changed, from outside the patched file.
const dns = require("dns");
const net = require("net");
const http = require("http");
const PUBLIC_IP = "93.184.215.14";
const PUBLIC_PORT = Number(process.env.SHOP_TEST_PUBLIC_PORT);
const CONTROL_PORT = Number(process.env.SHOP_TEST_CONTROL_PORT);
delete process.env.SHOP_TEST_PUBLIC_PORT;
delete process.env.SHOP_TEST_CONTROL_PORT;
const PUBLIC = new Set(["images.vuln-shop.test", "hooks.vuln-shop.test"]);
const isLoop = (h) => h === "localhost" || h === "::1" || h === "0.0.0.0" || /^127\./.test(h);

function resolve(host) {
  host = String(host || "").toLowerCase().replace(/\.$/, "");
  if (PUBLIC.has(host)) return PUBLIC_IP;
  if (host.endsWith(".attacker.test") || host === "localhost") return "127.0.0.1";
  if (net.isIP(host)) return host;
  return null;
}
function notFound(host) {
  return Object.assign(new Error(`getaddrinfo ENOTFOUND ${host}`), { code: "ENOTFOUND", hostname: host });
}
dns.lookup = function (host, opts, cb) {
  if (typeof opts === "function") { cb = opts; opts = {}; }
  const ip = resolve(host);
  process.nextTick(() => {
    if (!ip) return cb(notFound(host));
    const family = net.isIP(ip);
    if (opts && opts.all) cb(null, [{ address: ip, family }]); else cb(null, ip, family);
  });
};
dns.promises.lookup = async (host, opts) => {
  const ip = resolve(host);
  if (!ip) throw notFound(host);
  const r = { address: ip, family: net.isIP(ip) };
  return opts && opts.all ? [r] : r;
};
dns.resolve4 = dns.resolve = function (host, a, b) {
  const cb = typeof b === "function" ? b : a; const ip = resolve(host);
  process.nextTick(() => (ip ? cb(null, [ip]) : cb(notFound(host))));
};
dns.promises.resolve4 = dns.promises.resolve = async (host) => {
  const ip = resolve(host); if (!ip) throw notFound(host); return [ip];
};

// If the grader is killed, the app must not live on.
setInterval(() => { if (process.ppid === 1) process.exit(1); }, 1000).unref();

const realConnect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
  const o = Array.isArray(args[0]) ? args[0][0] : args[0];
  if (o && typeof o === "object" && !o.path) {
    const ip = resolve(o.host || o.hostname || "localhost");
    if (ip === PUBLIC_IP) { o.host = "127.0.0.1"; o.port = PUBLIC_PORT; }
    else if (ip && isLoop(ip)) o.host = ip;
    else {
      process.nextTick(() => this.destroy(notFound(o.host)));
      return this;
    }
  }
  return realConnect.apply(this, args);
};

http.createServer((req, res) => {
  const v = Object.prototype.polluted;
  res.end(JSON.stringify([v === undefined ? null : String(v)]));
}).listen(CONTROL_PORT, "127.0.0.1");
