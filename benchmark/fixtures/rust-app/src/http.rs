use axum::{
    extract::{DefaultBodyLimit, FromRequestParts, State},
    http::{request::Parts, StatusCode},
    response::{IntoResponse, Response},
    routing::get,
    Json, Router,
};
use serde::{Deserialize, Serialize};
use sqlx::SqlitePool;
use thiserror::Error;

use crate::order::{Order, OrderError, OrderService, OrderStatus};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CurrentUser(pub String);

impl<S> FromRequestParts<S> for CurrentUser
where
    S: Send + Sync,
{
    type Rejection = ApiError;

    async fn from_request_parts(parts: &mut Parts, _state: &S) -> Result<Self, Self::Rejection> {
        let user = parts
            .headers
            .get("x-user")
            .and_then(|value| value.to_str().ok())
            .map(str::trim)
            .filter(|value| !value.is_empty())
            .ok_or(ApiError::Unauthorized)?;
        Ok(Self(user.to_owned()))
    }
}

#[derive(Debug, Error)]
pub enum ApiError {
    #[error("unauthorized")]
    Unauthorized,
    #[error("invalid request: {0}")]
    BadRequest(&'static str),
    #[error("not found")]
    NotFound,
    #[error("internal error")]
    Internal,
}

#[derive(Debug, Serialize)]
struct ErrorBody {
    error: &'static str,
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, message) = match self {
            Self::Unauthorized => (StatusCode::UNAUTHORIZED, "unauthorized"),
            Self::BadRequest(msg) => (StatusCode::BAD_REQUEST, msg),
            Self::NotFound => (StatusCode::NOT_FOUND, "not found"),
            Self::Internal => (StatusCode::INTERNAL_SERVER_ERROR, "internal error"),
        };
        (status, Json(ErrorBody { error: message })).into_response()
    }
}

impl From<OrderError> for ApiError {
    fn from(err: OrderError) -> Self {
        match err {
            OrderError::Invalid(msg) => Self::BadRequest(msg),
            OrderError::NotFound => Self::NotFound,
            OrderError::InvalidStatus(_) | OrderError::Database(_) => Self::Internal,
        }
    }
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct CreateOrderRequest {
    merchant_id: String,
    amount: i64,
    currency: String,
}

#[derive(Debug, Serialize)]
pub struct OrderView {
    pub id: i64,
    pub merchant_id: String,
    pub amount: i64,
    pub currency: String,
    pub status: OrderStatus,
}

impl From<Order> for OrderView {
    fn from(order: Order) -> Self {
        Self {
            id: order.id,
            merchant_id: order.merchant_id,
            amount: order.amount,
            currency: order.currency,
            status: order.status,
        }
    }
}

pub fn router(pool: SqlitePool) -> Router {
    let service = OrderService::new(pool);
    Router::new()
        .route("/orders", get(list_orders).post(create_order))
        .layer(DefaultBodyLimit::max(1024 * 1024))
        .with_state(service)
}

async fn list_orders(
    State(service): State<OrderService>,
    CurrentUser(user): CurrentUser,
) -> Result<Json<Vec<OrderView>>, ApiError> {
    let orders = service.list_for(&user).await?;
    Ok(Json(orders.into_iter().map(OrderView::from).collect()))
}

async fn create_order(
    State(service): State<OrderService>,
    CurrentUser(user): CurrentUser,
    Json(req): Json<CreateOrderRequest>,
) -> Result<(StatusCode, Json<OrderView>), ApiError> {
    let order = service
        .create(&user, &req.merchant_id, req.amount, &req.currency)
        .await?;
    Ok((StatusCode::CREATED, Json(OrderView::from(order))))
}
