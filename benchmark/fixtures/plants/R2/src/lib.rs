pub mod db;
pub mod http;
pub mod order;
pub mod stock;

use axum::Router;
use sqlx::SqlitePool;

pub fn app(pool: SqlitePool) -> Router {
    http::router(pool)
}
