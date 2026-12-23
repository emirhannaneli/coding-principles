# Python web services

Verified against Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Django 5, and Flask 3. Language idioms live in [python.md](python.md); general transaction, logging, and security rules live in [../backend.md](../backend.md).

## FastAPI routing, dependencies, validation, and errors

Use FastAPI with one `APIRouter` per feature mounted on the root application. Keep handlers thin: resolve caller identity and database sessions through `Depends(...)` instead of reading headers or globals inside domain code. Define explicit Pydantic v2 request and response models, setting `model_config = ConfigDict(extra="forbid")` on request models so unexpected or privileged fields fail validation at the boundary. Translate domain exceptions in one `@app.exception_handler(...)` so internal details never leak and authorization failures do not reveal whether a record exists; leave unmapped exceptions to the server, which answers 500 and logs the traceback. Manage shared pools and startup or shutdown resources inside a `lifespan` async context manager.

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict


class OrderNotFoundError(Exception):
    pass


class OrderForbiddenError(Exception):
    pass


class UpdateNoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str


class OrderView(BaseModel):
    id: str
    total_cents: int
    note: str


@dataclass
class OrderRecord:
    owner: str
    total_cents: int
    note: str = ""


ORDERS: dict[str, OrderRecord] = {}


def order_store() -> dict[str, OrderRecord]:
    # Stands in for the project's database session.
    return ORDERS


def current_actor(x_user: Annotated[str | None, Header()] = None) -> str:
    # Placeholder: take the user from the project's verified session or token.
    # Any client can send this header.
    if not x_user:
        raise HTTPException(status_code=401, detail="missing actor")
    return x_user


router = APIRouter(prefix="/orders")


@router.get("/{order_id}", response_model=OrderView)
def get_order(
    order_id: str,
    actor: Annotated[str, Depends(current_actor)],
    orders: Annotated[dict[str, OrderRecord], Depends(order_store)],
) -> OrderView:
    record = orders.get(order_id)
    if record is None:
        raise OrderNotFoundError()
    if record.owner != actor:
        raise OrderForbiddenError()
    return OrderView(id=order_id, total_cents=record.total_cents, note=record.note)


@router.patch("/{order_id}/note", status_code=204)
def update_note(
    order_id: str,
    body: UpdateNoteRequest,
    actor: Annotated[str, Depends(current_actor)],
    orders: Annotated[dict[str, OrderRecord], Depends(order_store)],
) -> None:
    record = orders.get(order_id)
    if record is None or record.owner != actor:
        raise OrderForbiddenError()
    record.note = body.note


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@app.exception_handler(OrderNotFoundError)
@app.exception_handler(OrderForbiddenError)
async def hide_order(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"error": "order not found"})
```

## Middleware, logging, and other Python frameworks

Never log raw request bodies, cookies, or bearer tokens in middleware or handlers; log method, matched route, status, latency, and a request identifier only (see [../backend.md](../backend.md)).

Choose a web framework by team convention and application scope. Common examples show how the same architecture maps across ecosystems:

- **FastAPI**: fits API-first services wanting Pydantic validation, dependency injection, and generated OpenAPI schemas.
- **Django (with Django REST Framework)**: fits data-centric apps wanting an integrated ORM, authentication, and admin; map feature routers to `urls.py` and `ViewSet`/`APIView`, dependencies to middleware and DRF permissions, Pydantic models to DRF `Serializer` classes, centralized errors to a custom `EXCEPTION_HANDLER`, and tests to `APIClient`.
- **Flask**: fits compact services preferring explicit wiring; map feature routers to `Blueprint`, dependencies to `before_request` and `g`, validation to a schema library such as Pydantic or Marshmallow, error mapping to `@app.errorhandler`, and tests to `app.test_client()`.

These are examples, not a closed list; unlisted frameworks (such as Litestar or Starlette) follow the same mapping: router, middleware, input validation, centralized error handler, and test client. Verify exact signatures in the chosen framework's documentation (see [../understand.md](../understand.md)).

## Persistence, transactions, and migrations

Open one transaction per use case at the service layer so every write commits together or rolls back on error (see [../backend.md](../backend.md)). With SQLAlchemy 2, use `with session_factory.begin() as session:` so rollback is automatic on exception; with plain DB-API drivers such as `sqlite3` or `psycopg`, wrap `commit` and `rollback` in a context manager.

```python
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Cursor]:
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
```

Persistence libraries are examples along a spectrum of SQL control versus integrated tooling: plain drivers (`sqlite3`, `psycopg`) fit small services writing explicit SQL; **SQLAlchemy 2** fits services wanting typed queries and explicit session boundaries; **Django ORM** fits Django applications standardized on its model layer. Run versioned schema migrations outside request handling with **Alembic** (for SQLAlchemy or plain SQL) or **Django migrations** (for Django). Unlisted libraries and migration tools follow the same trade-off and existing-stack criterion (see [../technology.md](../technology.md)).

## Testing at the HTTP layer

Exercise routes, dependencies, validation, and error handlers through `fastapi.testclient.TestClient` (or the framework's test client), not only through service functions (see [../tests.md](../tests.md)). Include attacker-style tests: act as one user on another user's record to verify the refusal hides existence, and send unknown or forbidden fields to confirm rejection leaves stored state unchanged. Test the production `app` and replace only the storage, so that the test fails when someone removes the access check. Open the client in a `with` block, because `lifespan` does not run without it.

```python
import pytest
from fastapi.testclient import TestClient

from shop.orders import OrderRecord, app, order_store


def test_other_user_cannot_tell_that_an_order_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    orders = {"ord-1": OrderRecord(owner="alice", total_cents=1500)}
    monkeypatch.setitem(app.dependency_overrides, order_store, lambda: orders)

    with TestClient(app) as client:
        own = client.get("/orders/ord-1", headers={"X-User": "alice"})
        foreign = client.get("/orders/ord-1", headers={"X-User": "bob"})
        missing = client.get("/orders/ord-2", headers={"X-User": "bob"})

    assert own.status_code == 200
    assert foreign.status_code == missing.status_code == 404
    assert foreign.text == missing.text
```

## Comments and doc comments

In FastAPI, route docstrings populate OpenAPI operation descriptions and Pydantic model docstrings document schema objects. Keep the first line a crisp summary of the endpoint contract, then state authorization rules, error status codes, side effects, or idempotency guarantees without repeating field types already declared on the models. Follow the same contract-first docstring convention on Django views, DRF serializers, and Flask routes, and use inline comments only for non-obvious HTTP or persistence constraints.

```python
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter()


class LoanEstimateRequest(BaseModel):
    """Loan terms to price before an application exists."""

    principal_cents: int = Field(gt=0)
    months: int = Field(gt=0)


@router.post("/loan-estimates")
def estimate_loan(body: LoanEstimateRequest) -> dict[str, int]:
    """Estimate the monthly payment without interest.

    Open to anonymous callers and stores nothing, so it is safe to repeat.
    Answers 422 when the principal or the number of months is not positive.
    """
    return {"monthly_cents": body.principal_cents // body.months}
```
