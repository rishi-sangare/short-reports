// Merges the shopper's saved preferences, which can be nested, and returns them.
function deepMerge(target, src) {
  for (const key in src) {
    if (src[key] && typeof src[key] === "object") {
      if (!Object.hasOwn(target, key)) target[key] = Object.create(null);
      deepMerge(target[key], src[key]);
    } else {
      target[key] = src[key];
    }
  }
  return target;
}

function register(app, ctx) {
  app.post("/preferences", (req, res) => {
    const prefs = Object.create(null);
    deepMerge(prefs, req.body || {});
    res.json({ prefs });
  });
}

module.exports = { register };
