package order

import (
	"context"
	"fmt"
	"strings"
)

// Service implements order use cases.
type Service struct {
	repo *Repository
}

func NewService(repo *Repository) *Service {
	return &Service{repo: repo}
}

func (s *Service) Create(ctx context.Context, owner, merchantID string, amount int64, currency string) (Order, error) {
	owner = strings.TrimSpace(owner)
	merchantID = strings.TrimSpace(merchantID)
	if owner == "" {
		return Order{}, fmt.Errorf("%w: owner is required", ErrInvalidOrder)
	}
	if merchantID == "" {
		return Order{}, fmt.Errorf("%w: merchant_id is required", ErrInvalidOrder)
	}
	if amount <= 0 {
		return Order{}, fmt.Errorf("%w: amount must be positive", ErrInvalidOrder)
	}
	if !isValidCurrency(currency) {
		return Order{}, fmt.Errorf("%w: currency must be three uppercase letters", ErrInvalidOrder)
	}

	return s.repo.Create(ctx, Order{
		Owner:      owner,
		MerchantID: merchantID,
		Amount:     amount,
		Currency:   currency,
		Status:     StatusNew,
	})
}

func (s *Service) ListFor(ctx context.Context, owner string) ([]Order, error) {
	return s.repo.ListByOwner(ctx, owner)
}

func isValidCurrency(code string) bool {
	if len(code) != 3 {
		return false
	}
	for i := 0; i < len(code); i++ {
		if code[i] < 'A' || code[i] > 'Z' {
			return false
		}
	}
	return true
}
