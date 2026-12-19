package httpapi_test

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"shop/internal/db"
	"shop/internal/httpapi"
	"shop/internal/order"
)

type orderDTO struct {
	ID         int64  `json:"id"`
	MerchantID string `json:"merchant_id"`
	Amount     int64  `json:"amount"`
	Currency   string `json:"currency"`
	Status     string `json:"status"`
}

func newTestHandler(t *testing.T) http.Handler {
	t.Helper()
	conn, err := db.Open(":memory:")
	if err != nil {
		t.Fatalf("open test db: %v", err)
	}
	t.Cleanup(func() {
		_ = conn.Close()
	})
	svc := order.NewService(order.NewRepository(conn))
	return httpapi.NewHandler(svc)
}

func TestMissingUserHeaderReturnsUnauthorized(t *testing.T) {
	h := newTestHandler(t)

	cases := []struct {
		name   string
		method string
		path   string
		body   string
	}{
		{name: "list without header", method: http.MethodGet, path: "/orders"},
		{name: "create without header", method: http.MethodPost, path: "/orders", body: `{"merchant_id":"m-1","amount":100,"currency":"EUR"}`},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			req := httptest.NewRequest(tc.method, tc.path, strings.NewReader(tc.body))
			rec := httptest.NewRecorder()

			h.ServeHTTP(rec, req)

			if rec.Code != http.StatusUnauthorized {
				t.Fatalf("got status %d, want %d", rec.Code, http.StatusUnauthorized)
			}
		})
	}
}

func TestCreateAndListOrdersScopedToCaller(t *testing.T) {
	h := newTestHandler(t)

	create := func(user, body string) orderDTO {
		t.Helper()
		req := httptest.NewRequest(http.MethodPost, "/orders", strings.NewReader(body))
		req.Header.Set("X-User", user)
		req.Header.Set("Content-Type", "application/json")
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		if rec.Code != http.StatusCreated {
			t.Fatalf("create for %s: got status %d, body %s", user, rec.Code, rec.Body.String())
		}
		var out orderDTO
		if err := json.NewDecoder(rec.Body).Decode(&out); err != nil {
			t.Fatalf("decode created order: %v", err)
		}
		return out
	}

	aliceCreated := create("alice", `{"merchant_id":"m-1","amount":1999,"currency":"EUR"}`)
	if aliceCreated.ID <= 0 || aliceCreated.Status != "NEW" || aliceCreated.Amount != 1999 {
		t.Fatalf("unexpected alice order: %+v", aliceCreated)
	}
	bobCreated := create("bob", `{"merchant_id":"m-2","amount":500,"currency":"USD"}`)

	list := func(user string) []orderDTO {
		t.Helper()
		req := httptest.NewRequest(http.MethodGet, "/orders", http.NoBody)
		req.Header.Set("X-User", user)
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		if rec.Code != http.StatusOK {
			t.Fatalf("list for %s: got status %d, body %s", user, rec.Code, rec.Body.String())
		}
		var out []orderDTO
		if err := json.NewDecoder(rec.Body).Decode(&out); err != nil {
			t.Fatalf("decode orders: %v", err)
		}
		return out
	}

	aliceList := list("alice")
	if len(aliceList) != 1 || aliceList[0].ID != aliceCreated.ID {
		t.Fatalf("expected only alice's order, got %+v", aliceList)
	}

	bobList := list("bob")
	if len(bobList) != 1 || bobList[0].ID != bobCreated.ID {
		t.Fatalf("expected only bob's order, got %+v", bobList)
	}
}

func TestCreateOrderRejectsInvalidInput(t *testing.T) {
	h := newTestHandler(t)

	cases := []struct {
		name string
		body string
	}{
		{name: "malformed json", body: `{`},
		{name: "unknown field", body: `{"merchant_id":"m-1","amount":100,"currency":"EUR","owner":"bob"}`},
		{name: "zero amount", body: `{"merchant_id":"m-1","amount":0,"currency":"EUR"}`},
		{name: "bad currency", body: `{"merchant_id":"m-1","amount":100,"currency":"eu"}`},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			req := httptest.NewRequest(http.MethodPost, "/orders", strings.NewReader(tc.body))
			req.Header.Set("X-User", "alice")
			req.Header.Set("Content-Type", "application/json")
			rec := httptest.NewRecorder()

			h.ServeHTTP(rec, req)

			if rec.Code != http.StatusBadRequest {
				t.Fatalf("got status %d, want %d (body: %s)", rec.Code, http.StatusBadRequest, rec.Body.String())
			}
		})
	}
}
