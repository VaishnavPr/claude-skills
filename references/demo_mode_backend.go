// Demo Mode Backend Pattern
// This file shows how to implement demo mode in a Go HTTP server

package main

import (
	"encoding/json"
	"net/http"
	"sync"
)

// DemoState holds the current demo configuration
// Thread-safe with mutex for concurrent access
var demoState struct {
	Active    bool   `json:"active"`
	Text      string `json:"text"`
	Highlight string `json:"highlight"`
	Effect    string `json:"effect"`
	mu        sync.RWMutex
}

// handleDemoSet updates the demo state
// GET /api/demo-set?text=X&highlight=Y&effect=Z
func handleDemoSet(w http.ResponseWriter, r *http.Request) {
	text := r.URL.Query().Get("text")
	highlight := r.URL.Query().Get("highlight")
	effect := r.URL.Query().Get("effect")
	active := r.URL.Query().Get("active") != "false"

	demoState.mu.Lock()
	if text == "" && highlight == "" && effect == "" && !active {
		// Clear demo mode
		demoState.Active = false
		demoState.Text = ""
		demoState.Highlight = ""
		demoState.Effect = ""
	} else {
		// Enable demo mode
		demoState.Active = true
		if text != "" {
			demoState.Text = text
		}
		demoState.Highlight = highlight
		demoState.Effect = effect
	}
	demoState.mu.Unlock()

	json.NewEncoder(w).Encode(map[string]bool{"success": true})
}

// handleDemoStatus returns current demo state for frontend polling
// GET /api/demo-status
func handleDemoStatus(w http.ResponseWriter, r *http.Request) {
	demoState.mu.RLock()
	defer demoState.mu.RUnlock()

	json.NewEncoder(w).Encode(map[string]interface{}{
		"active":    demoState.Active,
		"text":      demoState.Text,
		"highlight": demoState.Highlight,
		"effect":    demoState.Effect,
	})
}

// Example API handler with demo mode support
func handleDashboard(w http.ResponseWriter, r *http.Request) {
	// Check demo mode first
	demoState.mu.RLock()
	isDemoMode := demoState.Active
	demoState.mu.RUnlock()

	if isDemoMode {
		// Return instant mock data
		mockData := map[string]interface{}{
			"source":      "demo_mode",
			"total_count": 1000,
			"items": []map[string]interface{}{
				{
					"id":     "1",
					"name":   "Demo Item 1",
					"status": "active",
				},
				{
					"id":     "2",
					"name":   "Demo Item 2",
					"status": "pending",
				},
			},
			"metrics": map[string]interface{}{
				"score":      85,
				"trend":      "up",
				"change":     "+12%",
			},
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockData)
		return
	}

	// Real implementation here...
	// This would normally call databases, external APIs, etc.
}

// Setup routes
func setupRoutes() {
	http.HandleFunc("/api/demo-set", handleDemoSet)
	http.HandleFunc("/api/demo-status", handleDemoStatus)
	http.HandleFunc("/api/dashboard", handleDashboard)
}

// Best Practices:
//
// 1. Always check demo mode at the START of handlers
// 2. Use RLock for reading (allows concurrent reads)
// 3. Return realistic mock data that showcases features
// 4. Include a "source": "demo_mode" field for debugging
// 5. Keep mock data varied (different statuses, risk levels, etc.)
// 6. Test handlers in both demo and real mode
