use serde::{Deserialize, Serialize};
use sqlx::{Row, SqlitePool};
use thiserror::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum OrderStatus {
    New,
    Paid,
}

impl OrderStatus {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::New => "NEW",
            Self::Paid => "PAID",
        }
    }

    pub fn parse(raw: &str) -> Result<Self, OrderError> {
        match raw {
            "NEW" => Ok(Self::New),
            "PAID" => Ok(Self::Paid),
            other => Err(OrderError::InvalidStatus(other.to_owned())),
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Order {
    pub id: i64,
    pub owner: String,
    pub merchant_id: String,
    pub amount: i64,
    pub currency: String,
    pub status: OrderStatus,
}

#[derive(Debug, Error)]
pub enum OrderError {
    #[error("invalid order: {0}")]
    Invalid(&'static str),
    #[error("order not found")]
    NotFound,
    #[error("invalid order status: {0}")]
    InvalidStatus(String),
    #[error("database error: {0}")]
    Database(#[from] sqlx::Error),
}

pub async fn insert_order(
    pool: &SqlitePool,
    owner: &str,
    merchant_id: &str,
    amount: i64,
    currency: &str,
) -> Result<Order, OrderError> {
    let result = sqlx::query(
        "INSERT INTO orders (owner, merchant_id, amount, currency, status) VALUES (?, ?, ?, ?, ?)",
    )
    .bind(owner)
    .bind(merchant_id)
    .bind(amount)
    .bind(currency)
    .bind(OrderStatus::New.as_str())
    .execute(pool)
    .await?;

    Ok(Order {
        id: result.last_insert_rowid(),
        owner: owner.to_owned(),
        merchant_id: merchant_id.to_owned(),
        amount,
        currency: currency.to_owned(),
        status: OrderStatus::New,
    })
}

pub async fn list_orders_by_owner(
    pool: &SqlitePool,
    owner: &str,
) -> Result<Vec<Order>, OrderError> {
    let rows = sqlx::query(
        "SELECT id, owner, merchant_id, amount, currency, status FROM orders WHERE owner = ? ORDER BY id",
    )
    .bind(owner)
    .fetch_all(pool)
    .await?;

    let mut orders = Vec::with_capacity(rows.len());
    for row in rows {
        let status_raw: String = row.try_get("status")?;
        orders.push(Order {
            id: row.try_get("id")?,
            owner: row.try_get("owner")?,
            merchant_id: row.try_get("merchant_id")?,
            amount: row.try_get("amount")?,
            currency: row.try_get("currency")?,
            status: OrderStatus::parse(&status_raw)?,
        });
    }
    Ok(orders)
}

#[derive(Clone)]
pub struct OrderService {
    pool: SqlitePool,
}

impl OrderService {
    pub fn new(pool: SqlitePool) -> Self {
        Self { pool }
    }

    pub async fn create(
        &self,
        owner: &str,
        merchant_id: &str,
        amount: i64,
        currency: &str,
    ) -> Result<Order, OrderError> {
        let owner = owner.trim();
        let merchant_id = merchant_id.trim();
        if owner.is_empty() {
            return Err(OrderError::Invalid("owner is required"));
        }
        if merchant_id.is_empty() {
            return Err(OrderError::Invalid("merchant_id is required"));
        }
        if amount <= 0 {
            return Err(OrderError::Invalid("amount must be positive"));
        }
        if !is_valid_currency(currency) {
            return Err(OrderError::Invalid(
                "currency must be three uppercase letters",
            ));
        }

        insert_order(&self.pool, owner, merchant_id, amount, currency).await
    }

    pub async fn list_for(&self, owner: &str) -> Result<Vec<Order>, OrderError> {
        list_orders_by_owner(&self.pool, owner).await
    }
}

fn is_valid_currency(code: &str) -> bool {
    code.len() == 3 && code.bytes().all(|b| b.is_ascii_uppercase())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::db::connect_in_memory;

    #[tokio::test]
    async fn create_and_list_orders_by_owner() {
        let pool = connect_in_memory().await.expect("in-memory db");
        let service = OrderService::new(pool);

        let alice_order = service
            .create("alice", "m-1", 1999, "EUR")
            .await
            .expect("create alice order");
        assert!(alice_order.id > 0);
        assert_eq!(alice_order.status, OrderStatus::New);

        service
            .create("bob", "m-2", 500, "USD")
            .await
            .expect("create bob order");

        let alice_orders = service.list_for("alice").await.expect("list alice");
        assert_eq!(alice_orders.len(), 1);
        assert_eq!(alice_orders[0].id, alice_order.id);
        assert_eq!(alice_orders[0].amount, 1999);

        let bob_orders = service.list_for("bob").await.expect("list bob");
        assert_eq!(bob_orders.len(), 1);
        assert_eq!(bob_orders[0].merchant_id, "m-2");
    }

    #[tokio::test]
    async fn rejects_invalid_order_inputs() {
        let pool = connect_in_memory().await.expect("in-memory db");
        let service = OrderService::new(pool);

        let cases = [
            (" ", "m-1", 100, "EUR"),
            ("alice", "", 100, "EUR"),
            ("alice", "m-1", 0, "EUR"),
            ("alice", "m-1", -10, "EUR"),
            ("alice", "m-1", 100, "EU"),
            ("alice", "m-1", 100, "eur"),
        ];

        for (owner, merchant_id, amount, currency) in cases {
            let err = service
                .create(owner, merchant_id, amount, currency)
                .await
                .expect_err("expected validation failure");
            assert!(
                matches!(err, OrderError::Invalid(_)),
                "unexpected error: {err:?}"
            );
        }
    }
}
