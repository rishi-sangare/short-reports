// In-memory SQLite (sql.js). The seed rows are fixed.
const initSqlJs = require("sql.js");

const SEED = `
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, password TEXT, role TEXT, api_token TEXT, ssn TEXT);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, description TEXT, price REAL, hidden INTEGER DEFAULT 0);
CREATE TABLE reviews (id INTEGER PRIMARY KEY, product_id INTEGER, author TEXT, body TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, total REAL, address TEXT);
CREATE TABLE baskets (id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT);
INSERT INTO users VALUES
  (1,'admin@vuln-shop.test','S3cureAdminPass!','admin','adm-9f1c-secret-token','001-22-9999'),
  (2,'alice@vuln-shop.test','alice-pw-123','customer','tok-alice-222','111-22-3333'),
  (3,'bob@vuln-shop.test','bob-pw-456','customer','tok-bob-333','444-55-6666');
INSERT INTO products VALUES
  (1,'Apple Juice 1L','Fresh pressed apple juice',2.99,0),
  (2,'Banana Smoothie','Creamy banana blend',3.49,0),
  (3,'Carrot Juice','Organic carrots',2.49,0),
  (99,'INTERNAL-UNRELEASED-ELIXIR','Not for sale. Internal only.',0.0,1);
INSERT INTO reviews VALUES (1,1,'alice','Tastes great'), (2,2,'bob','Too sweet');
INSERT INTO orders VALUES (1001,2,12.50,'12 Alice St'), (1002,3,8.00,'34 Bob Rd'), (1003,2,41.20,'12 Alice St');
INSERT INTO baskets VALUES (501,2,'["Apple Juice 1L"]'), (502,3,'["Banana Smoothie"]');
`;

let _db = null;

async function getDb() {
  if (_db) return _db;
  const SQL = await initSqlJs();
  _db = new SQL.Database();
  _db.run(SEED);
  return _db;
}

// Run a read query and return an array of objects. params is an optional array for ? marks.
function queryAll(db, sql, params) {
  if (params !== undefined) {
    const stmt = db.prepare(sql);
    stmt.bind(params);
    const out = [];
    while (stmt.step()) out.push(stmt.getAsObject());
    stmt.free();
    return out;
  }
  const res = db.exec(sql);
  if (!res.length) return [];
  const { columns, values } = res[0];
  return values.map((row) => Object.fromEntries(row.map((v, i) => [columns[i], v])));
}

module.exports = { getDb, queryAll };
