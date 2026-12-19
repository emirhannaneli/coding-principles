package stock

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
)

var ErrWarehouseNotFound = errors.New("warehouse not found")

// Repository persists warehouse stock quantities over *sql.DB.
type Repository struct {
	db *sql.DB
}

func NewRepository(db *sql.DB) *Repository {
	return &Repository{db: db}
}

func (r *Repository) Get(ctx context.Context, warehouse string) (int, error) {
	var quantity int
	err := r.db.QueryRowContext(ctx,
		`SELECT quantity FROM warehouse_stock WHERE warehouse = ?`,
		warehouse,
	).Scan(&quantity)
	if errors.Is(err, sql.ErrNoRows) {
		return 0, ErrWarehouseNotFound
	}
	if err != nil {
		return 0, fmt.Errorf("get stock for %q: %w", warehouse, err)
	}
	return quantity, nil
}

func (r *Repository) Save(ctx context.Context, warehouse string, quantity int) error {
	res, err := r.db.ExecContext(ctx,
		`UPDATE warehouse_stock SET quantity = ? WHERE warehouse = ?`,
		quantity, warehouse,
	)
	if err != nil {
		return fmt.Errorf("save stock for %q: %w", warehouse, err)
	}
	affected, err := res.RowsAffected()
	if err != nil {
		return fmt.Errorf("read affected rows for %q: %w", warehouse, err)
	}
	if affected == 0 {
		return ErrWarehouseNotFound
	}
	return nil
}

// Seed inserts the default north (10) and south (2) warehouse stock rows.
func Seed(ctx context.Context, conn *sql.DB) error {
	_, err := conn.ExecContext(ctx, `
		INSERT INTO warehouse_stock (warehouse, quantity) VALUES ('north', 10), ('south', 2)
		ON CONFLICT(warehouse) DO UPDATE SET quantity = excluded.quantity
	`)
	if err != nil {
		return fmt.Errorf("seed warehouse stock: %w", err)
	}
	return nil
}
