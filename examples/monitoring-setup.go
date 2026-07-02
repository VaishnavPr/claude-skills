package monitoring

import (
	"fmt"
	"time"
)

// MonitoringMetrics provides observability implementation
type MonitoringMetrics struct {
	name        string
	metrics     map[string]interface{}
	timestamp   time.Time
}

// NewMonitoringMetrics creates monitoring instance
func NewMonitoringMetrics(serviceName string) *MonitoringMetrics {
	return &MonitoringMetrics{
		name:      serviceName,
		metrics:   make(map[string]interface{}),
		timestamp: time.Now(),
	}
}

// PrometheusMetricsExample shows Prometheus metrics setup
func (m *MonitoringMetrics) PrometheusMetricsExample() string {
	return `# Application Prometheus Metrics Example

# HELP http_requests_total Total HTTP requests processed
# TYPE http_requests_total counter
http_requests_total{method="GET",path="/api/policies",status="200"} 15234
http_requests_total{method="GET",path="/api/policies",status="404"} 12
http_requests_total{method="POST",path="/api/policies",status="201"} 523

# HELP http_request_duration_seconds HTTP request latency
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{path="/api/policies",le="0.01"} 100
http_request_duration_seconds_bucket{path="/api/policies",le="0.1"} 500
http_request_duration_seconds_bucket{path="/api/policies",le="1.0"} 15000
http_request_duration_seconds_bucket{path="/api/policies",le="+Inf"} 15234

# HELP database_connection_pool_available Available database connections
# TYPE database_connection_pool_available gauge
database_connection_pool_available 8

# HELP cache_hit_ratio Cache hit rate
# TYPE cache_hit_ratio gauge
cache_hit_ratio 0.87

# HELP business_policies_active Active security policies
# TYPE business_policies_active gauge
business_policies_active{severity="CRITICAL"} 5
business_policies_active{severity="HIGH"} 12
business_policies_active{severity="MEDIUM"} 45
business_policies_active{severity="LOW"} 156
`
}

// AlertingRulesExample shows Prometheus alerting rules
func (m *MonitoringMetrics) AlertingRulesExample() string {
	return `groups:
- name: application-alerts
  interval: 1m
  rules:
  
  # Alert: High error rate
  - alert: HighErrorRate
    expr: |
      (
        sum(rate(http_requests_total{status=~"5.."}[5m])) /
        sum(rate(http_requests_total[5m]))
      ) > 0.05
    for: 5m
    labels:
      severity: critical
      team: platform
    annotations:
      summary: "High error rate detected"
      description: "Error rate is {{ $value | humanizePercentage }} for {{ $labels.instance }}"
  
  # Alert: High response time
  - alert: HighResponseTime
    expr: |
      histogram_quantile(0.95, 
        rate(http_request_duration_seconds_bucket[5m])
      ) > 1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High response time"
      description: "P95 latency is {{ $value }}s"
  
  # Alert: Low cache hit ratio
  - alert: LowCacheHitRatio
    expr: cache_hit_ratio < 0.80
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Cache hit ratio is low"
      description: "Cache hit ratio is {{ $value | humanizePercentage }}"
  
  # Alert: Database connection pool exhausted
  - alert: DBConnectionPoolExhausted
    expr: database_connection_pool_available < 2
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Database connection pool nearly exhausted"

- name: infrastructure-alerts
  rules:
  
  # Alert: Pod crash loop
  - alert: PodCrashLoop
    expr: |
      rate(kube_pod_container_status_restarts_total[15m]) > 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Pod {{ $labels.pod }} is in crash loop"
  
  # Alert: Node not ready
  - alert: NodeNotReady
    expr: |
      kube_node_status_condition{condition="Ready",status="true"} == 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Node {{ $labels.node }} is not ready"
  
  # Alert: High memory usage
  - alert: HighMemoryUsage
    expr: |
      container_memory_usage_bytes / container_spec_memory_limit_bytes > 0.9
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Container using {{ $value | humanizePercentage }} of memory"
`
}

// LoggingStructure shows structured logging format
func (m *MonitoringMetrics) LoggingStructure() string {
	return `# Structured Logging Example (JSON format)

{"timestamp":"2024-12-11T10:30:45.123Z","level":"INFO","service":"policy-service","request_id":"req-abc123","user_id":"user-456","action":"create_policy","policy_name":"DLP-Basic","result":"success","duration_ms":45}

{"timestamp":"2024-12-11T10:30:50.456Z","level":"ERROR","service":"policy-service","request_id":"req-xyz789","error":"database_connection_failed","error_code":"DB_CONNECT_001","retry_count":2,"duration_ms":15000}

{"timestamp":"2024-12-11T10:31:00.789Z","level":"WARN","service":"policy-service","request_id":"req-def012","warning":"cache_miss","cache_key":"policy:123","fallback":"database"}

# Log levels: DEBUG, INFO, WARN, ERROR, CRITICAL
# Always include: timestamp, level, service, request_id
# Include context: user_id, action, resource_id
# Include performance: duration_ms, status_code, error details
`
}

// DistributedTracingExample shows trace propagation
func (m *MonitoringMetrics) DistributedTracingExample() string {
	return `# Distributed Tracing with OpenTelemetry

Root Span: create-policy
├── Service: api-gateway
│   └── Span: validate-request (2ms)
├── Service: policy-service  
│   ├── Span: parse-request (1ms)
│   ├── Span: database-save (45ms)
│   │   └── Child: pg-query-execute
│   └── Span: cache-update (5ms)
├── Service: audit-service
│   └── Span: log-event (3ms)
└── Service: notification-service
    └── Span: send-webhook (100ms)

Total Duration: ~156ms

Trace ID: trace-abc123def456
Spans sent to Jaeger/Datadog for visualization
`
}

// DashboardExample shows key metrics to track
func (m *MonitoringMetrics) DashboardExample() string {
	return `Monitoring Dashboard - Policy Service

=== Availability ===
- Uptime: 99.95% (30 days)
- Error Rate: 0.23% (last hour)
- Success Rate: 99.77%

=== Performance ===
- P50 Response Time: 45ms
- P95 Response Time: 230ms
- P99 Response Time: 850ms
- Throughput: 5,234 req/sec

=== Resource Utilization ===
- CPU: 42% average (limit: 80%)
- Memory: 356MB / 512MB (69%)
- Connections: 45 / 100 available
- Disk: 78% used

=== Business Metrics ===
- Policies Created (24h): 1,234
- Policies Updated (24h): 567
- Policies Deleted (24h): 89
- Active Policies: 12,456

=== System Health ===
- Databases Online: 3/3
- Cache Nodes: 5/5
- Message Queue: 1,234 msgs backlog
- Last Deployment: 2 hours ago
`
}

// Example usage
func ExampleMonitoring() {
	m := NewMonitoringMetrics("policy-service")
	
	fmt.Println("=== Prometheus Metrics ===")
	fmt.Println(m.PrometheusMetricsExample())
	fmt.Println("\n=== Alerting Rules ===")
	fmt.Println(m.AlertingRulesExample()[:200])
	fmt.Println("\n=== Dashboard ===")
	fmt.Println(m.DashboardExample())
}
