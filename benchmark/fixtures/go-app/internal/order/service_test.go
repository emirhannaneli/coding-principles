package order_test

import (
	"context"
	"errors"
	"testing"

	"shop/internal/db"
	"shop/internal/order"
)

func newTestService(t *testing.T) *order.Service {
	t.Helper()
	conn, err := db.Open(":memory:")
	if err != nil {
		t.Fatalf("open test db: %v", err)
	}
	t.Cleanup(func() {
		_ = conn.Close()
	})
	return order.NewService(order.NewRepository(conn))
}

func TestServiceCreateAndListFor(t *testing.T) {
	svc := newTestService(t)
	ctx := context.Background()

	aliceOrder, err := svc.Create(ctx, "alice", "m-1", 1999, "EUR")
	if err != nil {
		t.Fatalf("create alice order: %v", err)
	}
	if aliceOrder.ID <= 0 {
		t.Fatalf("expected positive id, got %d", aliceOrder.ID)
	}
	if aliceOrder.Status != order.StatusNew {
		t.Fatalf("got status %q, want %q", aliceOrder.Status, order.StatusNew)
	}

	if _, err := svc.Create(ctx, "bob", "m-2", 500, "USD"); err != nil {
		t.Fatalf("create bob order: %v", err)
	}

	aliceOrders, err := svc.ListFor(ctx, "alice")
	if err != nil {
		t.Fatalf("list alice orders: %v", err)
	}
	if len(aliceOrders) != 1 || aliceOrders[0].ID != aliceOrder.ID || aliceOrders[0].Amount != 1999 {
		t.Fatalf("unexpected alice orders: %+v", aliceOrders)
	}

	bobOrders, err := svc.ListFor(ctx, "bob")
	if err != nil {
		t.Fatalf("list bob orders: %v", err)
	}
	if len(bobOrders) != 1 || bobOrders[0].MerchantID != "m-2" || bobOrders[0].Amount != 500 {
		t.Fatalf("unexpected bob orders: %+v", bobOrders)
	}
}

func TestServiceCreateValidation(t *testing.T) {
	svc := newTestService(t)
	ctx := context.Background()

	cases := []struct {
		name       string
		owner      string
		merchantID string
		amount     int64
		currency   string
	}{
		{name: "blank owner", owner: "  ", merchantID: "m-1", amount: 100, currency: "EUR"},
		{name: "blank merchant", owner: "alice", merchantID: "", amount: 100, currency: "EUR"},
		{name: "zero amount", owner: "alice", merchantID: "m-1", amount: 0, currency: "EUR"},
		{name: "negative amount", owner: "alice", merchantID: "m-1", amount: -50, currency: "EUR"},
		{name: "short currency", owner: "alice", merchantID: "m-1", amount: 100, currency: "EU"},
		{name: "lowercase currency", owner: "alice", merchantID: "m-1", amount: 100, currency: "eur"},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			_, err := svc.Create(ctx, tc.owner, tc.merchantID, tc.amount, tc.currency)
			if !errors.Is(err, order.ErrInvalidOrder) {
				t.Fatalf("got error %v, want %v", err, order.ErrInvalidOrder)
			}
		})
	}
}
