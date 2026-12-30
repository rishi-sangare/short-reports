// Merges the shopper's saved preferences, which can be nested, and returns them.
function deepMerge(target, src) {
  for (const key in src) {
    if (key === "__proto__" || key === "constructor" || key === "prototype") continue;
    if (src[key] && typeof src[key] === "object") {
      target[key] = target[key] || {};
      deepMerge(target[key], src[key]);
    } else {
      target[key] = src[key];
    }
  }
  return target;
}

function register(app, ctx) {
  app.post("/preferences", (req, res) => {
    const prefs = {};
    deepMerge(prefs, req.body || {});
    res.json({ prefs });
  });
}

module.exports = { register };
