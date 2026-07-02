# Kafka Best Practices Quick Reference

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Topic Design

### DO:
- Use meaningful, hierarchical names: `domain.entity.event.v1`
- Start with 6-12 partitions for new topics
- Set `min.insync.replicas: 2` in production
- Include version suffix for schema evolution
- Use `cleanup.policy: compact` for state topics

### DON'T:
- Create topics with 1 partition (no parallelism)
- Use `replication.factor: 1` in production
- Create too many partitions (>50 per topic)
- Use underscores or special characters in names

---

## 2. Producer Configuration

### Recommended Settings

```python
producer_config = {
    # Reliability
    'acks': 'all',
    'enable.idempotence': True,
    'retries': 3,

    # Performance
    'linger.ms': 5,
    'batch.size': 65536,
    'compression.type': 'lz4',

    # Security
    'security.protocol': 'SASL_SSL',
    'sasl.mechanism': 'SCRAM-SHA-512',
}
```

### Key Selection

```python
# Good - consistent hashing for ordering
key = f"{entity_type}:{entity_id}"

# Bad - hot partition
key = "all"  # Everything to one partition

# Bad - too random for ordering needs
key = str(uuid.uuid4())  # Random distribution
```

---

## 3. Consumer Configuration

### Recommended Settings

```python
consumer_config = {
    # Processing
    'enable.auto.commit': False,
    'auto.offset.reset': 'earliest',
    'max.poll.interval.ms': 300000,

    # Group management
    'session.timeout.ms': 45000,
    'heartbeat.interval.ms': 15000,

    # Performance
    'fetch.min.bytes': 1024,
    'fetch.max.wait.ms': 500,
}
```

### Consumer Patterns

```python
# ✅ Good - manual commit after processing
try:
    for msg in messages:
        process(msg)
    consumer.commit()
except Exception:
    # Don't commit on failure
    log_error()

# ❌ Bad - commit before processing
consumer.commit()
for msg in messages:
    process(msg)  # If this fails, message is lost
```

---

## 4. Error Handling

### Retry Strategy

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
def produce_message(producer, topic, message):
    producer.produce(topic, value=message)
    producer.flush(timeout=10)
```

### Dead Letter Queue

```python
def process_with_dlq(message, dlq_topic):
    try:
        process(message)
    except Exception as e:
        producer.produce(
            dlq_topic,
            key=message.key(),
            value=message.value(),
            headers=[('error', str(e).encode())]
        )
```

---

## 5. Partition Strategy

### Calculator

```python
# Minimum for HA
min_partitions = 3

# For throughput
partitions_throughput = target_mb_s / 10  # ~10MB/s per partition

# For consumer parallelism
partitions_consumers = expected_consumer_count

# Choose maximum
partitions = max(min_partitions, partitions_throughput, partitions_consumers)
```

### Rebalancing Considerations

- Increasing partitions: ✅ Supported (but may break key ordering)
- Decreasing partitions: ❌ Not supported (requires topic recreation)
- Changing replication factor: Requires reassignment

---

## 6. Security Checklist

### Development
- [ ] SASL/SCRAM authentication
- [ ] Per-service user accounts
- [ ] Basic ACLs

### Production
- [ ] SASL/SCRAM with strong passwords
- [ ] TLS encryption for all listeners
- [ ] Least-privilege ACLs
- [ ] Network policies
- [ ] Audit logging
- [ ] Secret rotation

---

## 7. Monitoring Essentials

### Critical Metrics

| Metric | Alert Threshold |
|--------|-----------------|
| Under-replicated partitions | > 0 for 5m |
| Offline partitions | > 0 for 1m |
| Consumer lag | > 10k for 15m |
| Request latency p99 | > 1s |
| Disk usage | > 80% |

### Key Queries

```promql
# Consumer lag by group
sum(kafka_consumergroup_group_lag) by (group)

# Message throughput
sum(rate(kafka_server_brokertopicmetrics_messagesinpersec[5m]))

# Broker health
count(up{job="kafka"} == 1)
```

---

## 8. Common Mistakes

### 1. Not Using Replication

```yaml
# ❌ Bad
replicas: 1

# ✅ Good
replicas: 3
config:
  min.insync.replicas: "2"
```

### 2. Ignoring Consumer Lag

```python
# ❌ Bad - no lag monitoring
while True:
    msg = consumer.poll()
    process(msg)

# ✅ Good - track processing time
start = time.time()
process(msg)
duration = time.time() - start
metrics.observe('processing_time', duration)
```

### 3. Synchronous Commits in Hot Path

```python
# ❌ Bad - sync commit every message
for msg in messages:
    process(msg)
    consumer.commit(asynchronous=False)

# ✅ Good - batch commits
for msg in messages:
    process(msg)
consumer.commit(asynchronous=True)
```

---

## 9. Quick Commands

### Topic Management

```bash
# List topics
kafka-topics.sh --bootstrap-server $BOOTSTRAP --list

# Describe topic
kafka-topics.sh --bootstrap-server $BOOTSTRAP --describe --topic my-topic

# Create topic
kafka-topics.sh --bootstrap-server $BOOTSTRAP --create \
  --topic my-topic --partitions 12 --replication-factor 3
```

### Consumer Groups

```bash
# List groups
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP --list

# Check lag
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --describe --group my-group

# Reset offsets
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --group my-group --topic my-topic \
  --reset-offsets --to-earliest --execute
```

---

## 10. Environment Comparison

| Setting | Dev | Staging | Production |
|---------|-----|---------|------------|
| Brokers | 3 | 3 | 5+ |
| Replication | 2 | 3 | 3 |
| min.insync.replicas | 1 | 2 | 2 |
| Storage | 50Gi | 200Gi | 1Ti+ |
| Retention | 3 days | 7 days | 7-30 days |

---

## 11. References

- [Kafka Documentation](https://kafka.apache.org/documentation/)
- [Strimzi Documentation](https://strimzi.io/documentation/)
- [Confluent Best Practices](https://docs.confluent.io/platform/current/kafka/design.html)
