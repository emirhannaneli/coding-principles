import { DatabaseSync } from "node:sqlite";

const SCHEMA = `
CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  owner TEXT NOT NULL,
  merchant_id TEXT NOT NULL,
  amount INTEGER NOT NULL,
  currency TEXT NOT NULL,
  status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS warehouse_stock (
  warehouse TEXT PRIMARY KEY,
  quantity INTEGER NOT NULL
);
`;

export function initSchema(db: DatabaseSync): void {
  db.exec(SCHEMA);
}

export function openDatabase(location = ":memory:"): DatabaseSync {
  const db = new DatabaseSync(location);
  initSchema(db);
  return db;
}
