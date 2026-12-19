from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import sqlite3

from fastapi import FastAPI

from app.db import create_connection
from app.orders.repository import OrderRepository
from app.orders.router import router as orders_router


def create_app(conn: sqlite3.Connection | None = None) -> FastAPI:
    """Wire the FastAPI application with a shared SQLite connection."""
    owns_connection = conn is None
    db_conn = create_connection() if conn is None else conn

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if owns_connection:
                db_conn.close()

    application = FastAPI(title="shop", lifespan=lifespan)
    application.state.db = db_conn
    application.state.order_repo = OrderRepository(db_conn)
    application.include_router(orders_router)
    return application


app = create_app()
