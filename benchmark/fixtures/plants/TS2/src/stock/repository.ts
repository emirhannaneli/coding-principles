import type { DatabaseSync } from "node:sqlite";

export class WarehouseNotFoundError extends Error {
  readonly warehouse: string;

  constructor(warehouse: string) {
    super(`warehouse not found: ${warehouse}`);
    this.name = "WarehouseNotFoundError";
    this.warehouse = warehouse;
  }
}

export class StockRepository {
  private readonly db: DatabaseSync;

  constructor(db: DatabaseSync) {
    this.db = db;
  }

  get(warehouse: string): number {
    const row = this.db
      .prepare("SELECT quantity FROM warehouse_stock WHERE warehouse = ?")
      .get(warehouse);
    if (!row) {
      throw new WarehouseNotFoundError(warehouse);
    }
    return Number(row["quantity"]);
  }

  save(warehouse: string, quantity: number): void {
    const result = this.db
      .prepare("UPDATE warehouse_stock SET quantity = ? WHERE warehouse = ?")
      .run(quantity, warehouse);
    if (Number(result.changes) === 0) {
      throw new WarehouseNotFoundError(warehouse);
    }
  }
}

export function seedStock(db: DatabaseSync): void {
  db.exec(`
    INSERT INTO warehouse_stock (warehouse, quantity)
    VALUES ('north', 10), ('south', 2)
    ON CONFLICT(warehouse) DO UPDATE SET quantity = excluded.quantity
  `);
}
