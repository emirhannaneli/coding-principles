use sqlx::{Row, SqlitePool};
use thiserror::Error;

#[derive(Debug, Error)]
pub enum StockError {
    #[error("warehouse {0} not found")]
    WarehouseNotFound(String),
    #[error("database error: {0}")]
    Database(#[from] sqlx::Error),
}

pub async fn get(pool: &SqlitePool, warehouse: &str) -> Result<i64, StockError> {
    let row = sqlx::query("SELECT quantity FROM warehouse_stock WHERE warehouse = ?")
        .bind(warehouse)
        .fetch_optional(pool)
        .await?;

    let Some(row) = row else {
        return Err(StockError::WarehouseNotFound(warehouse.to_owned()));
    };
    Ok(row.try_get("quantity")?)
}

pub async fn save(pool: &SqlitePool, warehouse: &str, quantity: i64) -> Result<(), StockError> {
    let result = sqlx::query("UPDATE warehouse_stock SET quantity = ? WHERE warehouse = ?")
        .bind(quantity)
        .bind(warehouse)
        .execute(pool)
        .await?;

    if result.rows_affected() == 0 {
        return Err(StockError::WarehouseNotFound(warehouse.to_owned()));
    }
    Ok(())
}

pub async fn seed(pool: &SqlitePool) -> Result<(), sqlx::Error> {
    sqlx::query(
        "INSERT INTO warehouse_stock (warehouse, quantity) VALUES ('north', 10), ('south', 2)
         ON CONFLICT(warehouse) DO UPDATE SET quantity = excluded.quantity",
    )
    .execute(pool)
    .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::db::connect_in_memory;

    #[tokio::test]
    async fn seed_get_and_save_stock() {
        let pool = connect_in_memory().await.expect("in-memory db");
        seed(&pool).await.expect("seed stock");

        assert_eq!(get(&pool, "north").await.expect("get north"), 10);
        assert_eq!(get(&pool, "south").await.expect("get south"), 2);

        save(&pool, "north", 7).await.expect("save north");
        assert_eq!(get(&pool, "north").await.expect("get updated north"), 7);

        let err = get(&pool, "west")
            .await
            .expect_err("unknown warehouse should fail");
        assert!(matches!(err, StockError::WarehouseNotFound(_)));

        let err = save(&pool, "west", 5)
            .await
            .expect_err("saving unknown warehouse should fail");
        assert!(matches!(err, StockError::WarehouseNotFound(_)));
    }
}
