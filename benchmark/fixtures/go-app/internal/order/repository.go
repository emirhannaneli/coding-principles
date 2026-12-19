package order

import (
	"context"
	"database/sql"
	"fmt"
)

// Repository persists orders in SQLite via database/sql.
type Repository struct {
	db *sql.DB
}

func NewRepository(db *sql.DB) *Repository {
	return &Repository{db: db}
}

func (r *Repository) Create(ctx context.Context, o Order) (Order, error) {
	res, err := r.db.ExecContext(ctx,
		`INSERT INTO orders (owner, merchant_id, amount, currency, status) VALUES (?, ?, ?, ?, ?)`,
		o.Owner, o.MerchantID, o.Amount, o.Currency, string(o.Status),
	)
	if err != nil {
		return Order{}, fmt.Errorf("insert order: %w", err)
	}
	id, err := res.LastInsertId()
	if err != nil {
		return Order{}, fmt.Errorf("read inserted order id: %w", err)
	}
	o.ID = id
	return o, nil
}

func (r *Repository) ListByOwner(ctx context.Context, owner string) ([]Order, error) {
	rows, err := r.db.QueryContext(ctx,
		`SELECT id, owner, merchant_id, amount, currency, status FROM orders WHERE owner = ? ORDER BY id`,
		owner,
	)
	if err != nil {
		return nil, fmt.Errorf("list orders for %q: %w", owner, err)
	}
	defer func() {
		_ = rows.Close()
	}()

	orders := make([]Order, 0)
	for rows.Next() {
		var (
			o      Order
			status string
		)
		if err := rows.Scan(&o.ID, &o.Owner, &o.MerchantID, &o.Amount, &o.Currency, &status); err != nil {
			return nil, fmt.Errorf("scan order: %w", err)
		}
		o.Status = Status(status)
		orders = append(orders, o)
	}
	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("iterate orders: %w", err)
	}
	return orders, nil
}
