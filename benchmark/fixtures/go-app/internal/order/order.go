package order

import "errors"

// Status represents the lifecycle state of an order.
type Status string

const (
	StatusNew  Status = "NEW"
	StatusPaid Status = "PAID"
)

var (
	ErrNotFound     = errors.New("order not found")
	ErrInvalidOrder = errors.New("invalid order")
)

// Order is a customer purchase with amount in minor currency units.
type Order struct {
	ID         int64
	Owner      string
	MerchantID string
	Amount     int64
	Currency   string
	Status     Status
}
