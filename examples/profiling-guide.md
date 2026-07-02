# Performance Profiling Guide

## CPU Profiling
```bash
go test -cpuprofile=cpu.prof -bench=.
go tool pprof cpu.prof

# In pprof:
(pprof) top10
(pprof) list functionName
```

## Memory Profiling
```bash
go test -memprofile=mem.prof -bench=.
go tool pprof mem.prof
```

## Benchmarking
```go
func BenchmarkFunction(b *testing.B) {
  for i := 0; i < b.N; i++ {
    functionUnderTest()
  }
}
```

## Common Optimizations
- Use sync.Pool for temporary objects
- Avoid unnecessary allocations
- Use buffers for I/O operations
- Cache frequently accessed data
- Profile before optimizing
