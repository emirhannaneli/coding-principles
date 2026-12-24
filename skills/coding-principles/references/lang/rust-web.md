# Rust web services

Verified against `axum 0.8`, `tokio 1`, `sqlx 0.8`, `serde 1`, `thiserror 2`, and `tracing 0.1`. Language idioms live in [rust.md](rust.md); general transaction, logging, and security rules live in [../backend.md](../backend.md).

## Axum routing, state, extractors, and errors

Use `axum` as the baseline recipe when running on `tokio` and `tower`. Define routes with `axum 0.8` brace path syntax (`"/orders/{id}"`), share dependencies via `State<T>` holding cheap-to-clone handles such as `Arc` or a connection pool, and use typed extractors (`Path`, `Json`, or a custom auth extractor) so handlers remain thin adapters without business logic. Translate domain errors in one error enum implementing `IntoResponse`: map authorization and missing-record failures to responses that do not reveal existence, and return generic messages for internal failures while logging details once at the boundary.

```rust
use std::{collections::HashMap, error::Error, sync::Arc};

use axum::{
    extract::{DefaultBodyLimit, Path, State},
    http::{HeaderMap, StatusCode},
    response::{IntoResponse, Response},
    routing::get,
    Json, Router,
};
use serde::Serialize;

#[derive(Debug, Serialize)]
pub struct OrderView {
    pub id: String,
    pub total_cents: i64,
}

#[derive(Debug, Serialize)]
struct ErrorBody {
    error: &'static str,
}

#[derive(Debug)]
pub enum ApiError {
    NotFound,
    Forbidden,
    BadRequest(&'static str),
    Internal(Box<dyn Error + Send + Sync>),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, message) = match self {
            Self::NotFound | Self::Forbidden => (StatusCode::NOT_FOUND, "order not found"),
            Self::BadRequest(msg) => (StatusCode::BAD_REQUEST, msg),
            Self::Internal(cause) => {
                tracing::error!(%cause, "request failed");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal error")
            }
        };
        (status, Json(ErrorBody { error: message })).into_response()
    }
}

pub struct Order {
    pub owner: String,
    pub total_cents: i64,
}

/// Lets only the owner read an order. The map stands in for the project's database.
pub struct OrderService {
    pub orders: HashMap<String, Order>,
}

impl OrderService {
    fn find(&self, actor: &str, id: &str) -> Result<OrderView, ApiError> {
        let order = self.orders.get(id).ok_or(ApiError::NotFound)?;
        if order.owner != actor {
            return Err(ApiError::Forbidden);
        }
        Ok(OrderView {
            id: id.to_owned(),
            total_cents: order.total_cents,
        })
    }
}

#[derive(Clone)]
pub struct AppState {
    pub orders: Arc<OrderService>,
}

async fn get_order(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path(id): Path<String>,
) -> Result<Json<OrderView>, ApiError> {
    // Placeholder: take the actor from the project's verified session or token.
    // Any client can send this header.
    let actor = headers
        .get("x-user")
        .and_then(|value| value.to_str().ok())
        .ok_or(ApiError::BadRequest("missing actor"))?;
    let order = state.orders.find(actor, &id)?;
    Ok(Json(order))
}

pub fn app(state: AppState) -> Router {
    Router::new()
        .route("/orders/{id}", get(get_order))
        .layer(DefaultBodyLimit::max(1024 * 1024))
        .with_state(state)
}
```

## Middleware, validation, logging, and shutdown

Compose cross-cutting concerns with `tower` layers (`.layer(...)` or `tower::ServiceBuilder`), pairing `DefaultBodyLimit::max(...)` with timeout, compression, and tracing layers from crates such as `tower-http` (verify exact layer constructors and feature flags in the crate documentation; see [../understand.md](../understand.md)). Validate request payloads on dedicated `#[serde(deny_unknown_fields)]` DTOs, adding a validation crate such as `validator` or `garde` when rules outgrow simple checks. Never log raw request bodies, cookies, or authorization tokens in tracing middleware; log method, matched path, status, latency, and a request identifier only (see [../backend.md](../backend.md)). Without a subscriber installed in `main` (such as `tracing_subscriber::fmt::init()`), `tracing` drops every event; without a request span carrying method and path, the error logged above names no request. Wire graceful shutdown with `axum::serve(listener, app).with_graceful_shutdown(...)` listening for OS termination signals so active requests finish before exit.

## Other Rust web frameworks

Choose a web framework by runtime fit and team convention:

- **`axum`**: fits services built on `tokio` and `tower` that want standard `tower` middleware composition and minimal macro magic.
- **`actix-web`**: fits teams wanting its mature extractor model, built-in middleware ecosystem, and worker-per-core design.
- **`rocket`**: fits teams preferring attribute-driven route declarations and built-in request guards and fairings.

These are examples, not a closed list; unlisted frameworks (such as `poem` or `salvo`) follow the same mapping: router, shared state, request extractors and validation, one centralized error-to-response type, middleware, and an in-process test client. Verify exact extractor and responder traits in the chosen framework's documentation.

## Persistence and transactions

With `sqlx 0.8`, open one transaction per use case via `pool.begin().await?`, execute every statement against `&mut *tx`, and finish with `tx.commit().await?`. If any earlier `?` returns an error, `tx` is dropped uncommitted and `sqlx` schedules a rollback automatically. An `UPDATE` that matches no row is not an error, so check `rows_affected()` before the commit. Use `sqlx::query!` when you want compile-time SQL checking against a schema or offline metadata, and apply versioned migrations explicitly (for example via `sqlx::migrate!()` or a dedicated migration CLI) outside request handling.

```rust
use std::num::NonZeroU32;

use sqlx::PgPool;

#[derive(Debug, thiserror::Error)]
pub enum BookingError {
    #[error("unknown trip or not enough free seats")]
    Unavailable,
    #[error(transparent)]
    Database(#[from] sqlx::Error),
}

pub async fn book_seats(
    pool: &PgPool,
    trip: &str,
    passenger: &str,
    seats: NonZeroU32,
) -> Result<(), BookingError> {
    let seats = i64::from(seats.get());
    let mut tx = pool.begin().await?;

    let taken = sqlx::query("UPDATE trips SET free = free - $1 WHERE id = $2 AND free >= $1")
        .bind(seats)
        .bind(trip)
        .execute(&mut *tx)
        .await?;
    if taken.rows_affected() != 1 {
        return Err(BookingError::Unavailable);
    }
    sqlx::query("INSERT INTO bookings (trip, passenger, seats) VALUES ($1, $2, $3)")
        .bind(trip)
        .bind(passenger)
        .bind(seats)
        .execute(&mut *tx)
        .await?;

    tx.commit().await?;
    Ok(())
}
```

Database crates are examples along a spectrum of SQL control versus ORM abstraction: `sqlx` suits teams writing async SQL directly; `diesel` suits teams wanting a compile-time typed query builder generated from schema definitions; `sea-orm` suits teams preferring async entity and ActiveRecord workflows. Unlisted persistence crates follow the same trade-off and existing-stack criterion (see [../technology.md](../technology.md)).

## Testing at the HTTP layer

Exercise routes, extractors, middleware, and error mapping directly through the `Router` using `tower::ServiceExt::oneshot` without opening a network socket (see [../backend.md](../backend.md) and [../tests.md](../tests.md)). Write attacker-style tests: act as one user against another user's record to confirm the refusal hides existence, and submit unknown or forbidden fields to confirm rejection and unchanged stored state. Build the app with its production constructor and replace only the storage, so that the test fails when someone removes the access check.

```rust
use std::{collections::HashMap, sync::Arc};

use axum::{
    body::{to_bytes, Body, Bytes},
    http::{Request, StatusCode},
    Router,
};
use shop::{app, AppState, Order, OrderService};
use tower::ServiceExt;

async fn read_order(app: &Router, actor: &str, id: &str) -> (StatusCode, Bytes) {
    let req = Request::builder()
        .uri(format!("/orders/{id}"))
        .header("x-user", actor)
        .body(Body::empty())
        .expect("valid test request");
    let res = app.clone().oneshot(req).await.expect("infallible router");
    let status = res.status();
    let body = to_bytes(res.into_body(), 1024).await.expect("short body");
    (status, body)
}

#[tokio::test]
async fn other_user_cannot_tell_order_exists() {
    let order = Order {
        owner: "alice".into(),
        total_cents: 1500,
    };
    let orders = HashMap::from([("ord-1".into(), order)]);
    let app = app(AppState {
        orders: Arc::new(OrderService { orders }),
    });

    let own = read_order(&app, "alice", "ord-1").await;
    let foreign = read_order(&app, "bob", "ord-1").await;
    let missing = read_order(&app, "bob", "ord-2").await;

    assert_eq!(own.0, StatusCode::OK);
    assert_eq!(foreign.0, StatusCode::NOT_FOUND);
    assert_eq!(foreign, missing);
}
```
