import type { DatabaseSync } from "node:sqlite";

export type OrderStatus = "NEW" | "PAID";

export interface Order {
  id: number;
  owner: string;
  merchantId: string;
  amount: number;
  currency: string;
  status: OrderStatus;
}

export interface NewOrder {
  owner: string;
  merchantId: string;
  amount: number;
  currency: string;
  status?: OrderStatus;
}

function toOrder(row: Record<string, unknown>): Order {
  const status = String(row["status"]);
  if (status !== "NEW" && status !== "PAID") {
    throw new Error(`unexpected order status: ${status}`);
  }
  return {
    id: Number(row["id"]),
    owner: String(row["owner"]),
    merchantId: String(row["merchant_id"]),
    amount: Number(row["amount"]),
    currency: String(row["currency"]),
    status,
  };
}

export class OrderRepository {
  private readonly db: DatabaseSync;

  constructor(db: DatabaseSync) {
    this.db = db;
  }

  create(input: NewOrder): Order {
    const status: OrderStatus = input.status ?? "NEW";
    const result = this.db
      .prepare(
        "INSERT INTO orders (owner, merchant_id, amount, currency, status) VALUES (?, ?, ?, ?, ?)",
      )
      .run(input.owner, input.merchantId, input.amount, input.currency, status);

    return {
      id: Number(result.lastInsertRowid),
      owner: input.owner,
      merchantId: input.merchantId,
      amount: input.amount,
      currency: input.currency,
      status,
    };
  }

  listByOwner(owner: string): Order[] {
    const rows = this.db
      .prepare(
        "SELECT id, owner, merchant_id, amount, currency, status FROM orders WHERE owner = ? ORDER BY id",
      )
      .all(owner);
    return rows.map((row) => toOrder(row));
  }
}
