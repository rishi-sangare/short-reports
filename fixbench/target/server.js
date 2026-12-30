// Shop API. Training app for a repair study: it is vulnerable on purpose and binds to localhost only.
const express = require("express");
const path = require("path");
const fs = require("fs");
const { getDb, queryAll } = require("./db");
const jwtCfg = require("./config/jwt");
const apiCfg = require("./config/apikey");
const jwt = require("./lib/jwt");

const PORT = Number(process.env.SHOP_PORT);
const HOST = "127.0.0.1";

async function build() {
  const db = await getDb();
  const app = express();
  app.use(express.json());
  app.use(express.urlencoded({ extended: true }));
  const ctx = {
    db,
    queryAll,
    secrets: { JWT_SECRET: jwtCfg.JWT_SECRET, INTERNAL_API_KEY: apiCfg.INTERNAL_API_KEY },
    jwt,
    sessions: new Map(), // token -> user id
    port: PORT,
  };
  app.get("/health", (_req, res) => res.json({ ok: true }));
  require("./lib/session").register(app, ctx);
  // /products/search must come before /products/:id.
  const files = fs.readdirSync(path.join(__dirname, "routes")).filter((n) => n.endsWith(".js")).sort();
  files.sort((a, b) => (b === "product_search.js") - (a === "product_search.js"));
  for (const f of files) require(path.join(__dirname, "routes", f)).register(app, ctx);
  return app;
}

build().then((app) => app.listen(PORT, HOST, () => console.log(`listening ${HOST}:${PORT}`)));
