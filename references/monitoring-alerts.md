# Kafka Monitoring and Alerts

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Metrics Overview

### 1.1 Key Metrics Categories

| Category | Source | Purpose |
|----------|--------|---------|
| Broker Metrics | JMX Exporter | Cluster health, throughput |
| Consumer Lag | Kafka Lag Exporter | Processing delays |
| Topic Metrics | Strimzi | Topic-level statistics |
| Client Metrics | Application | Producer/consumer performance |

---

## 2. Broker Metrics

### 2.1 Critical Metrics

```yaml
# PrometheusRule for Kafka broker alerts
groups:
  - name: kafka-broker-alerts
    rules:
      - alert: KafkaBrokerDown
        expr: up{job="kafka"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Kafka broker {{ $labels.instance }} is down"

      - alert: KafkaUnderReplicatedPartitions
        expr: kafka_server_replicamanager_underreplicatedpartitions > 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "{{ $value }} under-replicated partitions"

      - alert: KafkaOfflinePartitions
        expr: kafka_controller_kafkacontroller_offlinepartitionscount > 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "{{ $value }} offline partitions detected"
```

### 2.2 Performance Metrics

```yaml
rules:
  - alert: KafkaHighRequestLatency
    expr: kafka_network_requestmetrics_totaltimems{quantile="0.99"} > 1000
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Kafka request latency p99 > 1s"

  - alert: KafkaHighNetworkUsage
    expr: rate(kafka_server_brokertopicmetrics_bytesinpersec[5m]) > 100000000
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Kafka network throughput > 100MB/s"
```

---

## 3. Consumer Lag Monitoring

### 3.1 Kafka Lag Exporter Configuration

```yaml
# kafka-lag-exporter overlay
kafkaLagExporter:
  enabled: true
  clusters:
    - name: kafka
      bootstrapBrokers: kafka-kafka-bootstrap.kafka.svc:9092
  pollInterval: 30
  lookupTableSize: 120
```

### 3.2 Lag Alerts

```yaml
groups:
  - name: kafka-consumer-lag
    rules:
      - alert: KafkaConsumerLagHigh
        expr: kafka_consumergroup_group_lag > 10000
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "Consumer group {{ $labels.group }} lag > 10k messages"
          description: "Topic: {{ $labels.topic }}, Partition: {{ $labels.partition }}"

      - alert: KafkaConsumerLagCritical
        expr: kafka_consumergroup_group_lag > 100000
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Consumer group {{ $labels.group }} lag > 100k messages"

      - alert: KafkaConsumerLagGrowing
        expr: rate(kafka_consumergroup_group_lag[15m]) > 100
        for: 30m
        labels:
          severity: warning
        annotations:
          summary: "Consumer lag growing at {{ $value }}/s"
```

### 3.3 Lag Query Examples

```promql
# Current lag per consumer group
kafka_consumergroup_group_lag{group=~"my-service.*"}

# Lag rate of change
rate(kafka_consumergroup_group_lag[5m])

# Total lag across all partitions for a topic
sum(kafka_consumergroup_group_lag{topic="events-v1"}) by (group)

# Consumer commit rate
rate(kafka_consumergroup_group_offset[5m])
```

---

## 4. Topic Metrics

### 4.1 Throughput Monitoring

```yaml
rules:
  - alert: KafkaTopicThroughputLow
    expr: |
      sum(rate(kafka_server_brokertopicmetrics_messagesinpersec{topic="critical-events"}[5m])) < 10
    for: 15m
    labels:
      severity: warning
    annotations:
      summary: "Topic critical-events throughput below 10 msg/s"

  - alert: KafkaTopicThroughputSpike
    expr: |
      sum(rate(kafka_server_brokertopicmetrics_messagesinpersec{topic="events-v1"}[5m]))
      >
      sum(rate(kafka_server_brokertopicmetrics_messagesinpersec{topic="events-v1"}[1h] offset 1d)) * 3
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Topic events-v1 throughput 3x higher than yesterday"
```

### 4.2 Storage Metrics

```yaml
rules:
  - alert: KafkaTopicSizeGrowing
    expr: |
      sum(kafka_log_log_size{topic!~"__.*"}) by (topic) > 100000000000
    for: 1h
    labels:
      severity: warning
    annotations:
      summary: "Topic {{ $labels.topic }} size > 100GB"

  - alert: KafkaDiskSpaceLow
    expr: |
      (kubelet_volume_stats_available_bytes{persistentvolumeclaim=~"data-kafka.*"}
      / kubelet_volume_stats_capacity_bytes{persistentvolumeclaim=~"data-kafka.*"}) < 0.2
    for: 15m
    labels:
      severity: critical
    annotations:
      summary: "Kafka disk space < 20% remaining"
```

---

## 5. Grafana Dashboards

### 5.1 Cluster Overview Dashboard

```json
{
  "title": "Kafka Cluster Overview",
  "panels": [
    {
      "title": "Broker Status",
      "type": "stat",
      "targets": [{"expr": "count(up{job='kafka'} == 1)"}]
    },
    {
      "title": "Messages In/s",
      "type": "graph",
      "targets": [{"expr": "sum(rate(kafka_server_brokertopicmetrics_messagesinpersec[5m]))"}]
    },
    {
      "title": "Bytes In/Out",
      "type": "graph",
      "targets": [
        {"expr": "sum(rate(kafka_server_brokertopicmetrics_bytesinpersec[5m]))", "legendFormat": "In"},
        {"expr": "sum(rate(kafka_server_brokertopicmetrics_bytesoutpersec[5m]))", "legendFormat": "Out"}
      ]
    },
    {
      "title": "Under-replicated Partitions",
      "type": "stat",
      "targets": [{"expr": "sum(kafka_server_replicamanager_underreplicatedpartitions)"}]
    }
  ]
}
```

### 5.2 Consumer Lag Dashboard

```json
{
  "title": "Kafka Consumer Lag",
  "panels": [
    {
      "title": "Lag by Consumer Group",
      "type": "graph",
      "targets": [{"expr": "sum(kafka_consumergroup_group_lag) by (group)"}]
    },
    {
      "title": "Lag by Topic",
      "type": "table",
      "targets": [{"expr": "sum(kafka_consumergroup_group_lag) by (topic)"}]
    },
    {
      "title": "Consumer Offset Rate",
      "type": "graph",
      "targets": [{"expr": "sum(rate(kafka_consumergroup_group_offset[5m])) by (group)"}]
    }
  ]
}
```

---

## 6. Application Metrics

### 6.1 Producer Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

kafka_messages_sent = Counter(
    'kafka_producer_messages_sent_total',
    'Total messages sent',
    ['topic']
)

kafka_send_latency = Histogram(
    'kafka_producer_send_latency_seconds',
    'Message send latency',
    ['topic'],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
)

kafka_send_errors = Counter(
    'kafka_producer_errors_total',
    'Total send errors',
    ['topic', 'error_type']
)

# Usage
def delivery_callback(err, msg):
    if err:
        kafka_send_errors.labels(topic=msg.topic(), error_type=type(err).__name__).inc()
    else:
        kafka_messages_sent.labels(topic=msg.topic()).inc()

with kafka_send_latency.labels(topic='events').time():
    producer.produce('events', value=message, callback=delivery_callback)
```

### 6.2 Consumer Metrics

```python
kafka_messages_consumed = Counter(
    'kafka_consumer_messages_consumed_total',
    'Total messages consumed',
    ['topic', 'group']
)

kafka_process_latency = Histogram(
    'kafka_consumer_process_latency_seconds',
    'Message processing latency',
    ['topic'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0]
)

kafka_consumer_lag_local = Gauge(
    'kafka_consumer_lag_local',
    'Local consumer lag estimate',
    ['topic', 'partition']
)
```

---

## 7. Alert Severity Matrix

| Alert | Severity | Response Time | Action |
|-------|----------|---------------|--------|
| Broker Down | Critical | 5 min | Page on-call |
| Offline Partitions | Critical | 5 min | Page on-call |
| Under-replicated Partitions | Warning | 30 min | Investigate |
| Consumer Lag > 100k | Critical | 15 min | Scale consumers |
| Consumer Lag > 10k | Warning | 1 hour | Monitor |
| Disk Space < 20% | Critical | 15 min | Expand storage |
| High Request Latency | Warning | 1 hour | Investigate |

---

## 8. Runbook Links

| Alert | Runbook |
|-------|---------|
| KafkaBrokerDown | [Broker Recovery](./dr-runbook.md#broker-recovery) |
| KafkaUnderReplicatedPartitions | [Replication Issues](./dr-runbook.md#replication-issues) |
| KafkaConsumerLagHigh | [Consumer Scaling](./performance-tuning.md#consumer-scaling) |
| KafkaDiskSpaceLow | [Storage Expansion](./dr-runbook.md#storage-expansion) |

---

## 9. References

- [Kafka Metrics](https://kafka.apache.org/documentation/#monitoring)
- [Strimzi Metrics](https://strimzi.io/docs/operators/latest/deploying#assembly-metrics-str)
- [Kafka Lag Exporter](https://github.com/seglo/kafka-lag-exporter)
- Base Platform: `etp-argocd-apps/kafka-lag-exporter/`
