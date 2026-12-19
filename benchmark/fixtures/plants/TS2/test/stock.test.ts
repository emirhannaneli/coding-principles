import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { openDatabase } from "../src/db.ts";
import { StockRepository, WarehouseNotFoundError, seedStock } from "../src/stock/repository.ts";

describe("StockRepository", () => {
  it("seeds, reads, and updates warehouse stock", () => {
    const db = openDatabase();
    try {
      seedStock(db);
      const repo = new StockRepository(db);

      assert.equal(repo.get("north"), 10);
      assert.equal(repo.get("south"), 2);

      repo.save("north", 7);
      assert.equal(repo.get("north"), 7);

      assert.throws(() => repo.get("west"), WarehouseNotFoundError);
      assert.throws(() => repo.save("west", 5), WarehouseNotFoundError);
    } finally {
      db.close();
    }
  });
});
