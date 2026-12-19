import pytest

from app.db import create_connection
from app.stock.repository import StockRepository, WarehouseNotFoundError, seed_stock


def test_seed_get_and_save_stock() -> None:
    conn = create_connection()
    try:
        seed_stock(conn)
        repo = StockRepository(conn)

        assert repo.get("north") == 10
        assert repo.get("south") == 2

        repo.save("north", 7)
        assert repo.get("north") == 7

        with pytest.raises(WarehouseNotFoundError):
            repo.get("west")

        with pytest.raises(WarehouseNotFoundError):
            repo.save("west", 5)
    finally:
        conn.close()
