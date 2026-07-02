package main

import (
	"context"
	"fmt"
)

type TenantContext struct {
	TenantID string
	UserID   string
	Org      string
}

func (tc *TenantContext) Validate() error {
	if tc.TenantID == "" {
		return fmt.Errorf("tenant ID required")
	}
	if tc.UserID == "" {
		return fmt.Errorf("user ID required")
	}
	return nil
}

func extractTenantContext(r *http.Request) (*TenantContext, error) {
	tenantID := r.Header.Get("X-Tenant-ID")
	if tenantID == "" {
		tenantID = r.URL.Query().Get("tenant_id")
	}

	userID, ok := r.Context().Value("user_id").(string)
	if !ok {
		return nil, fmt.Errorf("user ID not in context")
	}

	tc := &TenantContext{
		TenantID: tenantID,
		UserID:   userID,
		Org:      "org:" + tenantID,
	}

	if err := tc.Validate(); err != nil {
		return nil, err
	}

	return tc, nil
}
