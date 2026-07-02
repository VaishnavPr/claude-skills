Writing Tests to Specification References

# # Test Types

# ## Unit Tests
- Test individual functions/methods
- Mock external dependencies
- Fast execution (< 100ms per test)
- High coverage (90%+)

```go
func TestValidateInput_EmptyString(t *testing.T) {
    err := Validate("")
    if err == nil {
        t.Error("expected error for empty string")
    }
}
```

# ## Integration Tests
- Test multiple components together
- Use real dependencies or test containers
- Slower execution (< 5s per test)
- Cover main workflows

```go
func TestCreateAndRetrievePolicy(t *testing.T) {
    // Setup real database
    // Create policy
    // Retrieve and verify
}
```

# ## End-to-End Tests
- Full application flow
- Real external services
- Slowest execution (> 5s)
- Cover critical paths

# # Testing Best Practices

✅ Write tests before or alongside code (TDD)
✅ Use table-driven tests for multiple scenarios
✅ Name tests descriptively: TestFunctionName_Scenario
✅ Keep tests independent - no shared state
✅ Mock external dependencies
✅ Test error cases, not just happy path
✅ Use subtests for clarity
✅ Achieve 90%+ code coverage
✅ Use testify/require for readable assertions

❌ Don't mix unit and integration tests
❌ Don't use sleep() for timing - use channels
❌ Don't share test data between tests
❌ Don't test private implementation details
❌ Don't ignore test failures
❌ Don't skip error case testing
❌ Don't create brittle tests tied to implementation

# # Test Structure Pattern

```go
func TestFunctionName_Scenario(t *testing.T) {
    // Arrange - Setup
    input := "test"
    expected := "result"
    
    // Act - Execute
    result := FunctionName(input)
    
    // Assert - Verify
    if result != expected {
        t.Fatalf("got %v, want %v", result, expected)
    }
}
```

# # Coverage Targets

| Component | Target |
|-----------|--------|
| Core Logic | 90%+ |
| API Handlers | 80%+ |
| Database Layer | 85%+ |
| Utilities | 95%+ |
| Error Paths | 100% |

# # Testing Tools

# ## Go
- `testing` - Built-in testing framework
- `testify/assert` - Assertion helpers
- `testify/require` - Assertion with immediate fail
- `mockery` - Mock generation
- `ginkgo` - BDD testing
- `httptest` - HTTP testing

# ## General
- Docker/Testcontainers for integration tests
- Faker libraries for test data
- Schema validation tools
- Performance profiling tools

# # References

- [Go Testing Best Practices](https://golang.org/doc/effective_go#testing)
- [Table-Driven Tests](https://github.com/golang/go/wiki/TableDrivenTests)
- [Testify Package](https://github.com/stretchr/testify)
- [TDD Principles](https://en.wikipedia.org/wiki/Test-driven_development)
