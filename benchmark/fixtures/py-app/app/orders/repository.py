import sqlite3

from app.orders.models import Order, OrderStatus


class OrderRepository:
    """Persists orders in SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(
        self,
        *,
        owner: str,
        merchant_id: str,
        amount: int,
        currency: str,
        status: OrderStatus = OrderStatus.NEW,
    ) -> Order:
        cursor = self._conn.execute(
            """
            INSERT INTO orders (owner, merchant_id, amount, currency, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (owner, merchant_id, amount, currency, status.value),
        )
        self._conn.commit()
        order_id = cursor.lastrowid
        assert order_id is not None
        return Order(
            id=order_id,
            owner=owner,
            merchant_id=merchant_id,
            amount=amount,
            currency=currency,
            status=status,
        )

    def list_by_owner(self, owner: str) -> list[Order]:
        rows = self._conn.execute(
            """
            SELECT id, owner, merchant_id, amount, currency, status
            FROM orders
            WHERE owner = ?
            ORDER BY id
            """,
            (owner,),
        ).fetchall()
        return [
            Order(
                id=row["id"],
                owner=row["owner"],
                merchant_id=row["merchant_id"],
                amount=row["amount"],
                currency=row["currency"],
                status=OrderStatus(row["status"]),
            )
            for row in rows
        ]
