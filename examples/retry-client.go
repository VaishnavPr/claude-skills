package client

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"time"

	"github.com/hashicorp/go-retryablehttp"
)

// RetryConfig holds retry configuration
type RetryConfig struct {
	MaxRetries      int
	MinBackoff      time.Duration
	MaxBackoff      time.Duration
	BackoffMultiplier float64
}

// APIClient wraps a resilient HTTP client
type APIClient struct {
	client    *retryablehttp.Client
	baseURL   string
	apiKey    string
	timeout   time.Duration
}

// NewAPIClient creates a new resilient API client
func NewAPIClient(baseURL, apiKey string, config RetryConfig) *APIClient {
	retryClient := retryablehttp.NewClient()
	retryClient.RetryMax = config.MaxRetries
	retryClient.RetryWaitMin = config.MinBackoff
	retryClient.RetryWaitMax = config.MaxBackoff
	retryClient.Backoff = exponentialBackoff

	// Add custom transport with connection pooling
	transport := &http.Transport{
		MaxIdleConns:        100,
		MaxIdleConnsPerHost: 10,
		MaxConnsPerHost:     100,
		IdleConnTimeout:     90 * time.Second,
	}
	retryClient.HTTPClient.Transport = transport

	return &APIClient{
		client:  retryClient,
		baseURL: baseURL,
		apiKey:  apiKey,
		timeout: 30 * time.Second,
	}
}

// exponentialBackoff implements exponential backoff strategy
func exponentialBackoff(min, max time.Duration, attemptNum int, resp *http.Response) time.Duration {
	if attemptNum == 0 {
		return min
	}
	backoff := time.Duration(1<<uint(attemptNum)) * min
	if backoff > max {
		backoff = max
	}
	return backoff
}

// Get performs a GET request with timeout context
func (c *APIClient) Get(ctx context.Context, path string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()

	req, err := retryablehttp.NewRequestWithContext(ctx, "GET", c.baseURL+path, nil)
	if err != nil {
		return nil, fmt.Errorf("failed to create request: %w", err)
	}

	req.Header.Add("Authorization", "Bearer "+c.apiKey)
	req.Header.Add("Accept", "application/json")

	resp, err := c.client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("request failed: %w", err)
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, fmt.Errorf("failed to read response: %w", err)
	}

	if resp.StatusCode >= 400 {
		return nil, fmt.Errorf("API error: status %d, body: %s", resp.StatusCode, string(body))
	}

	return body, nil
}

// Post performs a POST request with retry logic
func (c *APIClient) Post(ctx context.Context, path string, body io.Reader) ([]byte, error) {
	ctx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()

	req, err := retryablehttp.NewRequestWithContext(ctx, "POST", c.baseURL+path, body)
	if err != nil {
		return nil, fmt.Errorf("failed to create request: %w", err)
	}

	req.Header.Add("Authorization", "Bearer "+c.apiKey)
	req.Header.Add("Content-Type", "application/json")

	resp, err := c.client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("request failed: %w", err)
	}
	defer resp.Body.Close()

	respBody, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, fmt.Errorf("failed to read response: %w", err)
	}

	if resp.StatusCode >= 400 {
		return nil, fmt.Errorf("API error: status %d, body: %s", resp.StatusCode, string(respBody))
	}

	return respBody, nil
}

// Example usage
func ExampleUsage() {
	config := RetryConfig{
		MaxRetries:        3,
		MinBackoff:        1 * time.Second,
		MaxBackoff:        30 * time.Second,
		BackoffMultiplier: 2.0,
	}

	client := NewAPIClient(
		"https://api.example.com",
		"your-api-key",
		config,
	)

	ctx := context.Background()

	// GET request
	data, err := client.Get(ctx, "/v1/policies")
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}
	fmt.Printf("Got data: %s\n", string(data))
}
