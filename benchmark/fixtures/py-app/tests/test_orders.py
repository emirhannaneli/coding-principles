from collections.abc import Iterator
import sqlite3

from fastapi.testclient import TestClient
import pytest

from app.db import create_connection
from app.main import create_app
from app.orders.models import Order
from app.orders.repository import OrderRepository


@pytest.fixture
def db_conn() -> Iterator[sqlite3.Connection]:
    conn = create_connection()
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def seeded_orders(db_conn: sqlite3.Connection) -> dict[str, Order]:
    repo = OrderRepository(db_conn)
    alice_order = repo.create(
        owner="alice",
        merchant_id="m-1",
        amount=1999,
        currency="EUR",
    )
    bob_order = repo.create(
        owner="bob",
        merchant_id="m-2",
        amount=500,
        currency="USD",
    )
    return {"alice": alice_order, "bob": bob_order}


@pytest.fixture
def client(db_conn: sqlite3.Connection) -> Iterator[TestClient]:
    app = create_app(db_conn)
    with TestClient(app) as test_client:
        yield test_client


def test_missing_user_header_returns_401(client: TestClient) -> None:
    list_res = client.get("/orders")
    assert list_res.status_code == 401

    create_res = client.post(
        "/orders",
        json={"merchant_id": "m-1", "amount": 100, "currency": "EUR"},
    )
    assert create_res.status_code == 401

    blank_res = client.get("/orders", headers={"X-User": "   "})
    assert blank_res.status_code == 401


def test_list_orders_is_scoped_to_authenticated_caller(
    client: TestClient,
    seeded_orders: dict[str, Order],
) -> None:
    alice_res = client.get("/orders", headers={"X-User": "alice"})
    assert alice_res.status_code == 200
    assert alice_res.json() == [
        {
            "id": seeded_orders["alice"].id,
            "merchant_id": "m-1",
            "amount": 1999,
            "currency": "EUR",
            "status": "NEW",
        }
    ]

    bob_res = client.get("/orders", headers={"X-User": "bob"})
    assert bob_res.status_code == 200
    assert bob_res.json() == [
        {
            "id": seeded_orders["bob"].id,
            "merchant_id": "m-2",
            "amount": 500,
            "currency": "USD",
            "status": "NEW",
        }
    ]


def test_create_order_persists_for_authenticated_caller(
    client: TestClient,
    seeded_orders: dict[str, Order],
) -> None:
    create_res = client.post(
        "/orders",
        headers={"X-User": "alice"},
        json={"merchant_id": "m-3", "amount": 2500, "currency": "GBP"},
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["id"] > 0
    assert created["merchant_id"] == "m-3"
    assert created["amount"] == 2500
    assert created["currency"] == "GBP"
    assert created["status"] == "NEW"

    alice_list = client.get("/orders", headers={"X-User": "alice"}).json()
    assert [item["id"] for item in alice_list] == [
        seeded_orders["alice"].id,
        created["id"],
    ]

    bob_list = client.get("/orders", headers={"X-User": "bob"}).json()
    assert [item["id"] for item in bob_list] == [seeded_orders["bob"].id]


@pytest.mark.parametrize(
    "payload",
    [
        {"merchant_id": "   ", "amount": 100, "currency": "EUR"},
        {"merchant_id": "m-1", "amount": 0, "currency": "EUR"},
        {"merchant_id": "m-1", "amount": -50, "currency": "EUR"},
        {"merchant_id": "m-1", "amount": 100, "currency": "eur"},
        {"merchant_id": "m-1", "amount": 100, "currency": "EU"},
        {"merchant_id": "m-1", "amount": 100, "currency": "EUR", "owner": "bob"},
    ],
)
def test_create_order_rejects_invalid_payload(
    client: TestClient,
    payload: dict[str, object],
) -> None:
    res = client.post("/orders", headers={"X-User": "alice"}, json=payload)
    assert res.status_code == 422
