pub mod db;
pub mod http;
pub mod order;

use axum::Router;
use sqlx::SqlitePool;

pub fn app(pool: SqlitePool) -> Router {
    http::router(pool)
}
