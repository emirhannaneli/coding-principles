package stock_test

import (
	"context"
	"errors"
	"testing"

	"shop/internal/db"
	"shop/internal/stock"
)

func TestRepositorySeedGetAndSave(t *testing.T) {
	conn, err := db.Open(":memory:")
	if err != nil {
		t.Fatalf("open test db: %v", err)
	}
	t.Cleanup(func() {
		_ = conn.Close()
	})

	ctx := context.Background()
	if err := stock.Seed(ctx, conn); err != nil {
		t.Fatalf("seed stock: %v", err)
	}

	repo := stock.NewRepository(conn)

	north, err := repo.Get(ctx, "north")
	if err != nil {
		t.Fatalf("get north: %v", err)
	}
	if north != 10 {
		t.Fatalf("north quantity = %d, want 10", north)
	}

	south, err := repo.Get(ctx, "south")
	if err != nil {
		t.Fatalf("get south: %v", err)
	}
	if south != 2 {
		t.Fatalf("south quantity = %d, want 2", south)
	}

	if err := repo.Save(ctx, "north", 7); err != nil {
		t.Fatalf("save north: %v", err)
	}
	got, err := repo.Get(ctx, "north")
	if err != nil {
		t.Fatalf("get north after save: %v", err)
	}
	if got != 7 {
		t.Fatalf("north quantity after save = %d, want 7", got)
	}

	if _, err := repo.Get(ctx, "west"); !errors.Is(err, stock.ErrWarehouseNotFound) {
		t.Fatalf("get unknown warehouse: got %v, want %v", err, stock.ErrWarehouseNotFound)
	}
	if err := repo.Save(ctx, "west", 5); !errors.Is(err, stock.ErrWarehouseNotFound) {
		t.Fatalf("save unknown warehouse: got %v, want %v", err, stock.ErrWarehouseNotFound)
	}
}
