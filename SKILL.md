---
name: writing-tests-to-spec
description: Create comprehensive tests following SIA 7-layer testing pyramid with 90%+ coverage using Test-Driven Development (TDD). Use when Claude needs to write unit tests, integration tests, table-driven tests, mock-based tests, or test multi-tenant isolation. Triggers for requests to add tests, improve coverage, implement TDD, or validate tenant data isolation.
---

Generate comprehensive tests following the SIA 7-layer testing pyramid with 90%+ code coverage, using Test-Driven Development (TDD) practices.

- **Follow TDD workflow**: Write failing tests first, then implement
- **Achieve 90%+ coverage**: Comprehensive test suites with unit, integration, and E2E tests
- **Test multi-tenant isolation**: Verify tenant data cannot leak
- **Validate security**: Test authentication, authorization, input validation
- **Ensure reliability**: Test error cases, edge cases, timeouts, retries

Use this skill when:
- Starting new features (write tests FIRST)
- Increasing test coverage for existing code
- Testing API endpoints and business logic
- Validating security and isolation
- Creating regression test suites

<a id="security-property-validation"></a>
## Security Property Validation (REQUIRED)

> SecComp FedRamp Callout: Security-relevant changes or failures in authentication, authorization, encryption, secrets, logging, or compliance tests must be routed to Security Compliance (SecComp) for FedRamp control alignment. Include change summary, affected controls, risk score, mitigation, and verification checklist in the review.

Every service must explicitly test these security properties. These are not optional—they are mandatory requirements that must be validated by tests, not just assumed.

### A. Authentication & Authorization Testing
**Required Tests:**
- ✅ Valid credentials authenticate successfully
- ✅ Invalid/expired credentials are rejected
- ✅ Missing credentials (no token) are rejected
- ✅ Permission-based access control enforced
- ✅ Role-based access control (RBAC) enforced
- ✅ Token expiration is enforced

**Example:**
```go
func TestGetPolicy_RequiresAuthentication(t *testing.T) {
    tests := []struct {
        name        string
        token       string
        expectError bool
    }{
        {"valid token", "valid-token-123", false},
        {"invalid token", "invalid-token", true},
        {"expired token", "expired-token-456", true},
        {"no token", "", true},
    }
    
    for _, tt := range tests {
        policy, err := service.GetPolicy(ctx, "tenant-1", "policy-1", tt.token)
        if tt.expectError {
            require.Error(t, err)
        } else {
            require.NoError(t, err)
            assert.NotNil(t, policy)
        }
    }
}
```

### B. Tenant Isolation Testing (Critical for Multi-Tenant Systems)
**Required Tests:**
- ✅ Tenant A cannot read Tenant B's data
- ✅ Tenant A cannot modify Tenant B's data
- ✅ Tenant A cannot delete Tenant B's data
- ✅ Cross-tenant queries fail
- ✅ Batch operations respect tenant boundaries

**Example:**
```go
func TestTenantIsolation_NoDataLeakage(t *testing.T) {
    // Create policy for tenant-a
    policyA := createPolicy(t, "tenant-a", "Policy A")
    
    tests := []struct {
        name             string
        action           string
        tenantID         string
        expectedError    error
    }{
        {"read - tenant-b cannot access tenant-a", "read", "tenant-b", ErrUnauthorized},
        {"update - tenant-b cannot modify tenant-a", "update", "tenant-b", ErrUnauthorized},
        {"delete - tenant-b cannot delete tenant-a", "delete", "tenant-b", ErrUnauthorized},
    }
    
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            var err error
            switch tt.action {
            case "read":
                _, err = repo.GetPolicy(ctx, tt.tenantID, policyA.ID)
            case "update":
                _, err = repo.UpdatePolicy(ctx, tt.tenantID, policyA.ID, &UpdateRequest{})
            case "delete":
                err = repo.DeletePolicy(ctx, tt.tenantID, policyA.ID)
            }
            require.ErrorIs(t, err, tt.expectedError)
        })
    }
}
```

### C. Input Validation & Sanitization Testing
**Required Tests:**
- ✅ Empty/null inputs rejected
- ✅ Oversized inputs rejected
- ✅ Invalid format inputs rejected
- ✅ Special characters handled safely
- ✅ SQL injection attempts prevented
- ✅ Command injection attempts prevented
- ✅ XSS payloads escaped

**Example:**
```python
def test_create_policy_input_validation():
    """Input validation prevents injection attacks."""
    invalid_inputs = [
        {"name": "", "patterns": ["test"]},  # empty
        {"name": "x" * 256, "patterns": ["test"]},  # too long
        {"name": "'; DROP TABLE policies; --", "patterns": ["test"]},  # SQL injection
        {"name": "Test", "patterns": []},  # empty patterns
        {"name": "Test", "patterns": ["[invalid(regex"]},  # invalid regex
    ]
    
    for payload in invalid_inputs:
        response = client.post("/api/v1/policies", json=payload)
        assert response.status_code == 400, f"Should reject: {payload}"
```

### D. Data Encryption & PII Protection Testing
**Required Tests:**
- ✅ Sensitive data encrypted in transit (TLS)
- ✅ Sensitive data encrypted at rest
- ✅ PII not logged in plaintext
- ✅ Audit logs sanitize PII
- ✅ Password hashing verified (bcrypt/Argon2)
- ✅ Data export sanitizes PII

### E. API Security Properties Testing
**Required Tests:**
- ✅ Rate limiting enforced
- ✅ Request size limits enforced
- ✅ mTLS certificate validation works
- ✅ CORS headers correct
- ✅ Security headers present (CSP, X-Frame-Options, etc.)

### F. Audit Logging Testing
**Required Tests:**
- ✅ All sensitive operations logged
- ✅ Logs include required fields (user, action, resource, tenant, timestamp)
- ✅ Audit logs cannot be modified
- ✅ Audit trail enables compliance verification

**Example:**
```go
func TestAuditLogging_AllOperationsTracked(t *testing.T) {
    auditRepo.Clear()
    
    // Perform operation
    service.CreatePolicy(ctx, "tenant-1", &CreateRequest{Name: "Test"})
    
    // Verify audit log
    logs := auditRepo.GetLogs(ctx, "tenant-1")
    require.Len(t, logs, 1)
    
    log := logs[0]
    require.Equal(t, "CREATE", log.Action)
    require.Equal(t, "tenant-1", log.TenantID)
    require.NotEmpty(t, log.Timestamp)
    require.NotEmpty(t, log.UserID)
    require.NotEmpty(t, log.CorrelationID)
}
```

## Security Scanning Requirements (MANDATORY in CI/CD)

Every code change must pass security scanning. These are not optional.

### Static Application Security Testing (SAST)
```yaml
# Required tools - at least ONE must run and pass
- gosec (Go) - Scans for security vulnerabilities
- Snyk Code (Multi-language) - Dependency and code vulnerability scanning
- semgrep (Multi-language) - Custom security rules engine
- Wiz (Multi-language) - Cloud security platform with SAST

# What to scan for
- SQL injection vulnerabilities
- Command injection vulnerabilities
- Hardcoded secrets
- Unsafe cryptography
- XXE attacks
- Insecure dependencies
```

### Dependency Vulnerability Scanning
```yaml
# Required tools
- nancy (Go) - Vulnerability scanner for Go dependencies
- safety (Python) - Checks Python dependencies for CVEs
- Snyk - Universal dependency scanning

# What to check
- Known vulnerabilities in direct dependencies
- Known vulnerabilities in transitive dependencies
- License compliance
- Outdated dependencies
```

### Container Image Scanning (if containerized)
```yaml
# Required for Docker images
- Snyk Container - Container vulnerability scanning
- Wiz - Cloud security platform with container scanning

# What to check
- Base image vulnerabilities
- Runtime layer vulnerabilities
- Misconfigurations
```

### Secret Scanning
```yaml
# Required tool
- gitleaks - Scans for secrets in code

# What to detect
- Hardcoded API keys
- Credentials
- Database passwords
- Private keys
```

## Security Test Coverage Checklist

Before marking a PR as ready for review, verify:

```markdown
## Security Properties Validation Checklist

### Authentication & Authorization
- [ ] Tests verify authentication is required
- [ ] Tests verify authorization checks work
- [ ] Role-based access control tested
- [ ] Token expiration tested
- [ ] Tests file: auth_test.go or test_auth.py

### Tenant Isolation (Multi-tenant systems ONLY)
- [ ] All queries include tenant_id filter
- [ ] Cross-tenant access tests present
- [ ] Batch operations respect boundaries
- [ ] Tests file: isolation_test.go or test_isolation.py

### Input Validation
- [ ] All inputs validated for type/format
- [ ] Size limits enforced
- [ ] Special characters sanitized
- [ ] Injection tests present
- [ ] Tests file: validation_test.go or test_validation.py

### Data Protection
- [ ] Sensitive data encrypted in transit (TLS)
- [ ] Sensitive data encrypted at rest
- [ ] PII never logged in plaintext
- [ ] Audit logs sanitize PII
- [ ] Tests file: encryption_test.go or test_encryption.py

### Audit Logging
- [ ] Sensitive operations logged
- [ ] Logs include user, action, resource, timestamp
- [ ] Log immutability verified
- [ ] Tests file: audit_test.go or test_audit.py

### API Security
- [ ] Rate limiting configured
- [ ] Request size limits set
- [ ] CORS headers correct
- [ ] Security headers present
- [ ] Tests file: api_security_test.go or test_api_security.py

### Security Scanning Results
- [ ] SAST scan (gosec/Snyk): No critical/high findings
- [ ] Dependency scan: No known CVEs
- [ ] Secret scan: No secrets detected
- [ ] Container scan (if applicable): Passed
```

## SIA 7-Layer Testing Pyramid

```
                    ┌───────────┐
                    │  Manual   │ 1% - Exploratory testing
                    └───────────┘
                 ┌─────────────────┐
                 │  E2E Tests      │ 4% - Full user journeys
                 └─────────────────┘
              ┌──────────────────────┐
              │ Integration Tests    │ 10% - Service integration
              └──────────────────────┘
           ┌─────────────────────────────┐
           │  Contract Tests             │ 10% - API contracts
           └─────────────────────────────┘
        ┌──────────────────────────────────┐
        │  Component Tests                 │ 15% - Service components
        └──────────────────────────────────┘
     ┌──────────────────────────────────────────┐
     │  Unit Tests                              │ 50% - Functions/methods
     └──────────────────────────────────────────┘
  ┌──────────────────────────────────────────────────┐
  │  Static Analysis                                 │ 10% - Linting, security scans
  └──────────────────────────────────────────────────┘
```

## TDD Workflow (Red-Green-Refactor)

### Step 1: RED - Write Failing Test

```go
package service_test

import (
    "context"
    "testing"

    "github.com/stretchr/testify/assert"
    "github.com/stretchr/testify/require"
    "service/internal/service"
)

// Test doesn't compile yet - that's OK!
func TestPolicyService_CreatePolicy_Success(t *testing.T) {
    // Arrange
    svc := service.NewPolicyService(mockRepo, logger)
    req := &service.CreatePolicyRequest{
        Name:     "Test Policy",
        Type:     "DLP",
        Patterns: []string{"pattern1"},
        Severity: "HIGH",
        Enabled:  true,
    }

    // Act
    policy, err := svc.CreatePolicy(context.Background(), "tenant-123", req)

    // Assert
    require.NoError(t, err)
    assert.Equal(t, "Test Policy", policy.Name)
    assert.Equal(t, "tenant-123", policy.TenantID)
}
```

### Step 2: GREEN - Make Test Pass

Implement the minimum code to make the test pass.

### Step 3: REFACTOR - Improve Code

Clean up implementation while keeping tests green.

## Unit Tests (50% of test suite)

### Testing Service Layer

**✅ CORRECT: Comprehensive unit tests with table-driven approach**

```go
package service_test

import (
    "context"
    "errors"
    "testing"

    "github.com/golang/mock/gomock"
    "github.com/sirupsen/logrus"
    "github.com/stretchr/testify/assert"
    "github.com/stretchr/testify/require"

    "service/internal/models"
    "service/internal/repository"
    "service/internal/repository/mocks"
    "service/internal/service"
)

func TestPolicyService_CreatePolicy(t *testing.T) {
    tests := []struct {
        name          string
        tenantID      string
        request       *service.CreatePolicyRequest
        setupMock     func(*mocks.MockPolicyRepository)
        expectedError error
        validateFunc  func(*testing.T, *models.Policy)
    }{
        {
            name:     "success - creates policy with valid input",
            tenantID: "tenant-123",
            request: &service.CreatePolicyRequest{
                Name:        "Test Policy",
                Type:        "DLP",
                Patterns:    []string{"\\d{3}-\\d{2}-\\d{4}"},  // SSN pattern
                Severity:    "HIGH",
                Description: "Detects SSN patterns",
                Enabled:     true,
            },
            setupMock: func(m *mocks.MockPolicyRepository) {
                // Expect duplicate check
                m.EXPECT().
                    FindByName(gomock.Any(), "tenant-123", "Test Policy").
                    Return(nil, repository.ErrNotFound)

                // Expect create call
                m.EXPECT().
                    Create(gomock.Any(), gomock.Any()).
                    DoAndReturn(func(ctx context.Context, p *models.Policy) error {
                        assert.Equal(t, "tenant-123", p.TenantID)
                        assert.Equal(t, "Test Policy", p.Name)
                        return nil
                    })
            },
            expectedError: nil,
            validateFunc: func(t *testing.T, p *models.Policy) {
                assert.NotEmpty(t, p.ID)
                assert.Equal(t, "Test Policy", p.Name)
                assert.Equal(t, "tenant-123", p.TenantID)
                assert.True(t, p.Enabled)
            },
        },
        {
            name:     "error - duplicate policy name",
            tenantID: "tenant-123",
            request: &service.CreatePolicyRequest{
                Name:     "Existing Policy",
                Type:     "DLP",
                Patterns: []string{"test"},
                Severity: "LOW",
            },
            setupMock: func(m *mocks.MockPolicyRepository) {
                existing := &models.Policy{
                    ID:       "policy-1",
                    TenantID: "tenant-123",
                    Name:     "Existing Policy",
                }
                m.EXPECT().
                    FindByName(gomock.Any(), "tenant-123", "Existing Policy").
                    Return(existing, nil)
            },
            expectedError: service.ErrDuplicatePolicy,
        },
        {
            name:     "error - invalid regex pattern",
            tenantID: "tenant-123",
            request: &service.CreatePolicyRequest{
                Name:     "Bad Pattern Policy",
                Type:     "DLP",
                Patterns: []string{"[invalid(regex"},  // Invalid regex
                Severity: "MEDIUM",
            },
            setupMock:     func(m *mocks.MockPolicyRepository) {},
            expectedError: service.ErrInvalidPattern,
        },
        {
            name:     "error - empty pattern",
            tenantID: "tenant-123",
            request: &service.CreatePolicyRequest{
                Name:     "Empty Pattern",
                Type:     "DLP",
                Patterns: []string{""},
                Severity: "LOW",
            },
            setupMock:     func(m *mocks.MockPolicyRepository) {},
            expectedError: service.ErrInvalidPattern,
        },
        {
            name:     "error - repository failure",
            tenantID: "tenant-123",
            request: &service.CreatePolicyRequest{
                Name:     "Test Policy",
                Type:     "DLP",
                Patterns: []string{"test"},
                Severity: "HIGH",
            },
            setupMock: func(m *mocks.MockPolicyRepository) {
                m.EXPECT().
                    FindByName(gomock.Any(), gomock.Any(), gomock.Any()).
                    Return(nil, repository.ErrNotFound)
                m.EXPECT().
                    Create(gomock.Any(), gomock.Any()).
                    Return(errors.New("database connection failed"))
            },
            expectedError: errors.New("failed to create policy"),
        },
    }

    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            // Setup
            ctrl := gomock.NewController(t)
            defer ctrl.Finish()

            mockRepo := mocks.NewMockPolicyRepository(ctrl)
            tt.setupMock(mockRepo)

            logger := logrus.New()
            logger.SetOutput(ioutil.Discard)  // Silence logs in tests

            svc := service.NewPolicyService(mockRepo, logger)

            // Execute
            policy, err := svc.CreatePolicy(context.Background(), tt.tenantID, tt.request)

            // Assert
            if tt.expectedError != nil {
                require.Error(t, err)
                assert.ErrorIs(t, err, tt.expectedError)
                assert.Nil(t, policy)
            } else {
                require.NoError(t, err)
                require.NotNil(t, policy)
                if tt.validateFunc != nil {
                    tt.validateFunc(t, policy)
                }
            }
        })
    }
}

func TestPolicyService_GetPolicy_TenantIsolation(t *testing.T) {
    // This test specifically validates tenant isolation
    ctrl := gomock.NewController(t)
    defer ctrl.Finish()

    mockRepo := mocks.NewMockPolicyRepository(ctrl)
    logger := logrus.New()
    svc := service.NewPolicyService(mockRepo, logger)

    policyID := "policy-123"
    correctTenantID := "tenant-123"
    wrongTenantID := "tenant-456"

    // Setup: Policy belongs to tenant-123
    mockRepo.EXPECT().
        FindByID(gomock.Any(), policyID).
        Return(&models.Policy{
            ID:       policyID,
            TenantID: correctTenantID,
            Name:     "Test Policy",
        }, nil)

    // Act: Try to access with wrong tenant
    policy, err := svc.GetPolicy(context.Background(), wrongTenantID, policyID)

    // Assert: Should be denied
    assert.Error(t, err)
    assert.ErrorIs(t, err, service.ErrUnauthorized)
    assert.Nil(t, policy)
}
```

### Testing Handlers

```go
package handlers_test

import (
    "bytes"
    "encoding/json"
    "net/http"
    "net/http/httptest"
    "testing"

    "github.com/gin-gonic/gin"
    "github.com/golang/mock/gomock"
    "github.com/stretchr/testify/assert"
)

func TestCreatePolicyHandler_Success(t *testing.T) {
    gin.SetMode(gin.TestMode)
    ctrl := gomock.NewController(t)
    defer ctrl.Finish()

    // Setup mock service
    mockService := mocks.NewMockPolicyService(ctrl)
    mockService.EXPECT().
        CreatePolicy(gomock.Any(), "tenant-123", gomock.Any()).
        Return(&models.Policy{ID: "policy-1", Name: "Test"}, nil)

    // Create request
    body := `{"name": "Test Policy", "type": "DLP"}`
    req := httptest.NewRequest(http.MethodPost, "/api/v1/policies", bytes.NewBufferString(body))
    req.Header.Set("Content-Type", "application/json")
    req.Header.Set("X-Tenant-ID", "tenant-123")

    // Create response recorder
    w := httptest.NewRecorder()
    router := gin.New()
    router.POST("/api/v1/policies", handlers.NewPolicyHandler(mockService).Create)
    router.ServeHTTP(w, req)

    // Assert
    assert.Equal(t, http.StatusCreated, w.Code)
}
```

## Additional Resources

See [references/](references/) for more detailed examples and patterns.

## Best Practices

### DO
- Write failing tests first (TDD: Red-Green-Refactor)
- Use table-driven tests for comprehensive coverage
- Test edge cases, error conditions, and boundary values
- Mock external dependencies for unit tests
- Test tenant isolation explicitly (cross-tenant access prevention)
- Aim for 90%+ code coverage with meaningful tests
- Use descriptive test names that explain the scenario

### DON'T
- Write tests after implementation (loses TDD benefits)
- Test implementation details instead of behavior
- Skip error case testing
- Use real databases in unit tests (use integration tests)
- Write tests that depend on execution order
- Mock everything (test real integrations where appropriate)
- Ignore flaky tests (fix or remove them)

---

<a id="performance-load-testing"></a>
## 5. Performance & Load Testing

### 5.1 Performance Testing Requirements

MUST include performance tests for:
- API response time under normal load (p50, p95, p99)
- Memory usage patterns and leak detection
- CPU utilization under sustained load
- Database query performance (< 50ms for OLTP queries)
- Concurrent request handling
- Resource cleanup and connection pooling

### 5.2 Load Testing Strategy

MUST test scenarios:
- **Baseline**: Normal expected production load
- **2x Load**: Double expected traffic
- **10x Load**: Stress test for capacity planning
- **Sustained Load**: 30+ minutes at 2x capacity
- **Spike Test**: Sudden traffic increase (0 → 10x in 30s)
- **Soak Test**: Extended duration (8+ hours) to detect memory leaks

### 5.3 Performance Acceptance Criteria

```yaml
performance_targets:
  api_endpoints:
    p50_latency: "< 100ms"
    p95_latency: "< 250ms"
    p99_latency: "< 500ms"
    error_rate: "< 0.1%"
  
  database_queries:
    oltp_queries: "< 50ms"
    analytical_queries: "< 2s"
    connection_pool: "100 connections"
  
  resources:
    memory_baseline: "< 500MB"
    memory_under_load: "< 2GB"
    cpu_under_2x_load: "< 80%"
    cpu_under_10x_load: "< 95%"
```

### 5.4 Go Load Testing Examples

#### Using k6 for HTTP Load Testing

```javascript
// load_test.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '2m', target: 100 },   // Ramp up to 100 users
    { duration: '5m', target: 100 },   // Stay at 100 users
    { duration: '2m', target: 200 },   // Ramp to 200 users
    { duration: '5m', target: 200 },   // Stay at 200 users
    { duration: '2m', target: 0 },     // Ramp down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<250', 'p(99)<500'],
    'errors': ['rate<0.01'],
  },
};

export default function() {
  const res = http.get('https://api.example.com/users');
  
  const success = check(res, {
    'status is 200': (r) => r.status === 200,
    'response time < 200ms': (r) => r.timings.duration < 200,
  });
  
  errorRate.add(!success);
  sleep(1);
}
```

#### Go Benchmark Tests

```go
// service_benchmark_test.go
package service

import (
	"context"
	"testing"
	"time"
)

func BenchmarkUserServiceGetUser(b *testing.B) {
	svc := NewUserService()
	ctx := context.Background()
	userID := "test-user-123"
	
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		_, err := svc.GetUser(ctx, userID)
		if err != nil {
			b.Fatalf("GetUser failed: %v", err)
		}
	}
}

func BenchmarkConcurrentRequests(b *testing.B) {
	svc := NewUserService()
	ctx := context.Background()
	
	b.ResetTimer()
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			_, err := svc.ListUsers(ctx, 1, 20)
			if err != nil {
				b.Fatalf("ListUsers failed: %v", err)
			}
		}
	})
}

func BenchmarkDatabaseQuery(b *testing.B) {
	db := setupTestDB(b)
	defer db.Close()
	
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		var count int
		err := db.QueryRow("SELECT COUNT(*) FROM users WHERE tenant_id = $1", "tenant-1").Scan(&count)
		if err != nil {
			b.Fatalf("Query failed: %v", err)
		}
	}
}
```

### 5.5 Python Load Testing with Locust

```python
# locustfile.py
from locust import HttpUser, task, between
import random

class APIUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login once per user"""
        response = self.client.post("/auth/login", json={
            "username": "test@example.com",
            "password": "test123"
        })
        self.token = response.json()["token"]
    
    @task(3)
    def get_user(self):
        user_id = random.randint(1, 1000)
        self.client.get(
            f"/users/{user_id}",
            headers={"Authorization": f"Bearer {self.token}"},
            name="/users/[id]"
        )
    
    @task(1)
    def list_users(self):
        self.client.get(
            "/users?page=1&limit=20",
            headers={"Authorization": f"Bearer {self.token}"}
        )
    
    @task(1)
    def create_user(self):
        self.client.post(
            "/users",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "email": f"user{random.randint(1000, 9999)}@example.com",
                "name": "Test User"
            }
        )

# Run with: locust -f locustfile.py --host=https://api.example.com
```

### 5.6 Test Environment Parity

MUST verify configuration parity between test and production:

```python
# test_config_parity.py
import pytest
import yaml

def test_resource_limits_match():
    """Ensure test environment mirrors production resource limits"""
    with open('config/prod.yaml') as f:
        prod_config = yaml.safe_load(f)
    
    with open('config/test.yaml') as f:
        test_config = yaml.safe_load(f)
    
    # Resource limits should be identical
    assert test_config['resources']['memory'] == prod_config['resources']['memory']
    assert test_config['resources']['cpu'] == prod_config['resources']['cpu']
    assert test_config['database']['connection_pool'] == prod_config['database']['connection_pool']

def test_external_dependencies_available():
    """Verify all external services are accessible in test env"""
    import requests
    
    services = [
        "https://test-api.example.com/health",
        "https://test-db.example.com/ping",
        "https://test-cache.example.com/health",
    ]
    
    for service in services:
        response = requests.get(service, timeout=5)
        assert response.status_code == 200, f"{service} is not available"
```

### 5.7 Performance Testing Checklist

- [ ] Benchmark critical code paths (< 1ms for hot paths)
- [ ] Load test at 2x expected production traffic
- [ ] Stress test at 10x capacity
- [ ] Run soak tests for 8+ hours to detect memory leaks
- [ ] Test with production-like data volumes
- [ ] Verify database query performance (< 50ms OLTP)
- [ ] Test concurrent request handling
- [ ] Measure and document p50/p95/p99 latencies
- [ ] Verify test environment matches production resources
- [ ] Document performance baselines and acceptance criteria

---

## Related Skills

- **[test-driven-development](workflow-methodology/test-driven-development/SKILL.md)**: Use for TDD workflow discipline (RED-GREEN-REFACTOR cycle)
- **[load-testing](../load-testing/SKILL.md)**: Use for detailed k6/Locust load testing patterns and capacity planning
- **[cicd-pipeline-design](../cicd-pipeline-design/SKILL.md)**: Use for integrating tests into CI/CD pipelines
- **[kmi-secrets-management](../kmi-secrets-management/SKILL.md)**: Use for secret rotation testing requirements
- **[monitoring-observability](../monitoring-observability/SKILL.md)**: Use for test metrics collection and performance monitoring
- **[verification-before-completion](workflow-methodology/verification-before-completion/SKILL.md)**: Use for verifying test results before claiming completion
