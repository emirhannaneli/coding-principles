import sqlite3


class WarehouseNotFoundError(Exception):
    """Raised when a warehouse does not exist in warehouse_stock."""


class StockRepository:
    """Persists warehouse stock quantities in SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def get(self, warehouse: str) -> int:
        row = self._conn.execute(
            "SELECT quantity FROM warehouse_stock WHERE warehouse = ?",
            (warehouse,),
        ).fetchone()
        if row is None:
            raise WarehouseNotFoundError(f"warehouse not found: {warehouse}")
        return int(row["quantity"])

    def save(self, warehouse: str, quantity: int) -> None:
        cursor = self._conn.execute(
            "UPDATE warehouse_stock SET quantity = ? WHERE warehouse = ?",
            (quantity, warehouse),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            raise WarehouseNotFoundError(f"warehouse not found: {warehouse}")


def seed_stock(conn: sqlite3.Connection) -> None:
    """Insert the default north (10) and south (2) warehouse stock rows."""
    conn.execute(
        """
        INSERT INTO warehouse_stock (warehouse, quantity)
        VALUES ('north', 10), ('south', 2)
        ON CONFLICT(warehouse) DO UPDATE SET quantity = excluded.quantity
        """
    )
    conn.commit()
