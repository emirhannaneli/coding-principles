import sqlite3

SCHEMA = """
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
"""


def init_schema(conn: sqlite3.Connection) -> None:
    """Apply the database schema to an existing SQLite connection."""
    conn.executescript(SCHEMA)


def create_connection(dsn: str = ":memory:") -> sqlite3.Connection:
    """Open a SQLite connection usable across FastAPI worker threads and create the schema."""
    conn = sqlite3.connect(dsn, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn
