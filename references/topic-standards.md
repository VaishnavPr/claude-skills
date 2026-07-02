# Kafka Topic Standards

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Naming Conventions

### 1.1 Format

```
{domain}.{entity}.{event-type}.{version}
```

### 1.2 Examples

| Topic Name | Description |
|------------|-------------|
| `ail.detection.created.v1` | Detection events from AI Labeling |
| `etp.user.updated.v1` | User update events |
| `platform.audit.log.v1` | Platform audit logs |
| `data.pipeline.status.v1` | Pipeline status updates |

### 1.3 Rules

- Use lowercase with dots as separators
- Include version suffix for schema evolution
- Avoid special characters except dots and hyphens
- Maximum length: 249 characters

---

## 2. Partitioning Strategy

### 2.1 Partition Count Guidelines

| Use Case | Partitions | Rationale |
|----------|------------|-----------|
| Low volume (<100 msg/s) | 3-6 | Match replica count |
| Medium volume (100-1K msg/s) | 12 | Balance parallelism |
| High volume (>1K msg/s) | 24-48 | Maximize throughput |
| Ordered per entity | Entity count / 10 | Ensure ordering |

### 2.2 Partition Key Selection

```python
# Good: Entity-based key for ordering
producer.produce(
    topic='orders.created.v1',
    key=str(order.customer_id),  # Orders per customer stay ordered
    value=order.to_json()
)

# Good: Random distribution for throughput
producer.produce(
    topic='logs.application.v1',
    key=str(uuid.uuid4()),  # Maximize parallelism
    value=log_entry.to_json()
)

# Avoid: Hot partition key
# producer.produce(key="all")  # All messages to one partition
```

### 2.3 Formula

```python
def calculate_partitions(
    target_throughput_mb_s: float,
    consumer_throughput_mb_s: float = 10,
    replication_factor: int = 3
) -> int:
    """Calculate optimal partition count."""
    min_partitions = max(3, replication_factor)
    throughput_based = int(target_throughput_mb_s / consumer_throughput_mb_s)
    return max(min_partitions, throughput_based)

# Example: 50 MB/s target
partitions = calculate_partitions(50)  # Result: 5, rounded to 6
```

---

## 3. Retention Policies

### 3.1 Time-Based Retention

```yaml
kafkaTopics:
  - name: events.transactional.v1
    config:
      retention.ms: "604800000"     # 7 days
      retention.bytes: "-1"         # Unlimited size

  - name: logs.application.v1
    config:
      retention.ms: "259200000"     # 3 days
      retention.bytes: "10737418240" # 10GB per partition
```

### 3.2 Compacted Topics

```yaml
kafkaTopics:
  - name: entities.state.v1
    config:
      cleanup.policy: "compact"
      min.compaction.lag.ms: "3600000"  # 1 hour before compaction
      delete.retention.ms: "86400000"   # Keep tombstones 24h
      segment.bytes: "104857600"        # 100MB segments
```

### 3.3 Hybrid (Compact + Delete)

```yaml
kafkaTopics:
  - name: entities.changelog.v1
    config:
      cleanup.policy: "compact,delete"
      retention.ms: "2592000000"  # 30 days
      min.compaction.lag.ms: "3600000"
```

### 3.4 Retention Guidelines

| Data Type | Retention | Policy |
|-----------|-----------|--------|
| Transactional events | 7 days | delete |
| Audit logs | 90 days | delete |
| Entity state | Infinite | compact |
| CDC changes | 30 days | compact,delete |
| Metrics | 3 days | delete |

---

## 4. Replication Configuration

### 4.1 Standard Configuration

```yaml
kafkaTopics:
  - name: critical.events.v1
    replicas: 3
    config:
      min.insync.replicas: "2"  # Require 2 replicas for ack
```

### 4.2 Environment Defaults

| Environment | Replicas | min.insync.replicas |
|-------------|----------|---------------------|
| Development | 1 | 1 |
| Staging | 2 | 1 |
| Production | 3 | 2 |

---

## 5. Topic Templates

### 5.1 Standard Event Topic

```yaml
kafkaTopics:
  - name: domain.entity.event.v1
    partitions: 12
    replicas: 3
    config:
      retention.ms: "604800000"
      min.insync.replicas: "2"
      cleanup.policy: "delete"
      compression.type: "lz4"
```

### 5.2 High-Throughput Topic

```yaml
kafkaTopics:
  - name: telemetry.metrics.v1
    partitions: 24
    replicas: 3
    config:
      retention.ms: "86400000"  # 1 day
      retention.bytes: "53687091200"  # 50GB per partition
      min.insync.replicas: "2"
      compression.type: "zstd"
      segment.bytes: "1073741824"  # 1GB segments
```

### 5.3 Compacted State Topic

```yaml
kafkaTopics:
  - name: entities.current-state.v1
    partitions: 12
    replicas: 3
    config:
      cleanup.policy: "compact"
      min.compaction.lag.ms: "3600000"
      delete.retention.ms: "86400000"
      min.insync.replicas: "2"
      segment.bytes: "104857600"  # 100MB
```

---

## 6. Schema Management

### 6.1 Schema Registry Integration

```yaml
# confluent-schema-registry overlay
schemaRegistry:
  enabled: true
  compatibilityLevel: BACKWARD
```

### 6.2 Schema Evolution Rules

| Change Type | Allowed | Example |
|-------------|---------|---------|
| Add optional field | ✅ | New field with default |
| Remove optional field | ✅ | Consumers ignore unknown |
| Change field type | ❌ | Breaking change |
| Rename field | ❌ | Breaking change |
| Add required field | ❌ | Breaking change |

### 6.3 Version Transitions

```python
# When breaking changes needed, create new topic version
# Old: domain.entity.created.v1
# New: domain.entity.created.v2

# Migration pattern:
# 1. Deploy consumers for v2
# 2. Deploy producers for v2
# 3. Drain v1 consumers
# 4. Deprecate v1 topic
```

---

## 7. Topic Lifecycle

### 7.1 Creation Process

1. Define topic in `kafka-overlay-values.yaml`
2. Submit PR for review
3. ArgoCD syncs topic creation
4. Verify via Kafka UI or CLI

### 7.2 Modification Process

```yaml
# Safe to modify:
- retention.ms
- retention.bytes
- max.message.bytes

# Requires migration:
- partitions (can only increase)
- replication.factor
- cleanup.policy
```

### 7.3 Deletion Process

1. Ensure no active producers
2. Drain all consumer groups
3. Remove from overlay
4. Topic deleted on sync

---

## 8. References

- [Kafka Topic Configuration](https://kafka.apache.org/documentation/#topicconfigs)
- [Strimzi Topic Operator](https://strimzi.io/docs/operators/latest/configuring#type-KafkaTopic-reference)
- Base Platform: `etp-argocd-apps/kafka-operator/`
