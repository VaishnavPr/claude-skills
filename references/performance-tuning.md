# Kafka Performance Tuning

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Producer Optimization

### 1.1 Batching Configuration

```python
producer_config = {
    # Batching
    'linger.ms': 5,              # Wait up to 5ms for batch
    'batch.size': 65536,         # 64KB batch size
    'batch.num.messages': 10000, # Max messages per batch

    # Compression
    'compression.type': 'lz4',   # lz4 for low latency, zstd for high ratio
    'compression.level': 1,      # Lower = faster

    # Buffer
    'buffer.memory': 67108864,   # 64MB buffer
    'max.block.ms': 60000,       # Block if buffer full
}
```

### 1.2 Throughput vs Latency

| Scenario | linger.ms | batch.size | compression |
|----------|-----------|------------|-------------|
| Low latency | 0-1 | 16KB | none/lz4 |
| Balanced | 5-10 | 64KB | lz4 |
| High throughput | 50-100 | 256KB | zstd |

### 1.3 Idempotent Producer

```python
# Enable exactly-once semantics
producer_config = {
    'enable.idempotence': True,
    'acks': 'all',
    'retries': 2147483647,  # Max retries
    'max.in.flight.requests.per.connection': 5,
}
```

---

## 2. Consumer Optimization

### 2.1 Fetch Configuration

```python
consumer_config = {
    # Fetch tuning
    'fetch.min.bytes': 1024,           # 1KB minimum
    'fetch.max.bytes': 52428800,       # 50MB max
    'fetch.max.wait.ms': 500,          # Wait up to 500ms
    'max.partition.fetch.bytes': 1048576,  # 1MB per partition

    # Polling
    'max.poll.records': 500,           # Records per poll
    'max.poll.interval.ms': 300000,    # 5 min processing window

    # Session
    'session.timeout.ms': 45000,
    'heartbeat.interval.ms': 15000,
}
```

### 2.2 Consumer Scaling

```python
def calculate_consumer_instances(
    partition_count: int,
    avg_processing_time_ms: float,
    target_throughput_msg_s: float
) -> int:
    """Calculate optimal consumer instance count."""
    # Messages one consumer can process per second
    consumer_throughput = 1000 / avg_processing_time_ms

    # Consumers needed for throughput
    throughput_consumers = target_throughput_msg_s / consumer_throughput

    # Can't exceed partition count
    return min(partition_count, int(throughput_consumers) + 1)

# Example: 12 partitions, 50ms per message, 100 msg/s target
consumers = calculate_consumer_instances(12, 50, 100)
# Result: 5 consumers
```

### 2.3 Commit Strategies

```python
# Manual commit (recommended for reliability)
consumer_config['enable.auto.commit'] = False

while True:
    msgs = consumer.consume(num_messages=100, timeout=1.0)
    for msg in msgs:
        try:
            process(msg)
        except Exception:
            # Handle error - don't commit failed message
            continue
    consumer.commit(asynchronous=False)

# Batch commit for performance
BATCH_SIZE = 100
processed = 0
while True:
    msg = consumer.poll(1.0)
    if msg:
        process(msg)
        processed += 1
        if processed >= BATCH_SIZE:
            consumer.commit(asynchronous=True)
            processed = 0
```

---

## 3. Broker Optimization

### 3.1 Thread Configuration

```yaml
kafka:
  config:
    # Network threads (I/O)
    num.network.threads: 8

    # I/O threads (disk operations)
    num.io.threads: 16

    # Request handler threads
    num.replica.fetchers: 4

    # Background threads
    background.threads: 10
```

### 3.2 Memory Configuration

```yaml
kafka:
  config:
    # Socket buffers
    socket.send.buffer.bytes: 1048576      # 1MB
    socket.receive.buffer.bytes: 1048576   # 1MB

    # Request queue
    queued.max.requests: 500

    # Log segment
    log.segment.bytes: 1073741824          # 1GB
    log.segment.delete.delay.ms: 60000

  jvmOptions:
    "-Xmx": "6g"
    "-Xms": "6g"
    "-XX:+UseG1GC": true
    "-XX:MaxGCPauseMillis": "20"
    "-XX:InitiatingHeapOccupancyPercent": "35"
```

### 3.3 Replication Tuning

```yaml
kafka:
  config:
    # Replication
    num.replica.fetchers: 4
    replica.fetch.max.bytes: 10485760       # 10MB
    replica.fetch.wait.max.ms: 500
    replica.lag.time.max.ms: 30000

    # ISR
    min.insync.replicas: 2
    unclean.leader.election.enable: false
```

---

## 4. Storage Optimization

### 4.1 Log Configuration

```yaml
kafka:
  config:
    # Segment management
    log.segment.bytes: 1073741824           # 1GB segments
    log.segment.ms: 604800000               # 7 day max segment age

    # Cleanup
    log.cleanup.policy: delete
    log.retention.hours: 168                # 7 days
    log.retention.bytes: -1                 # Unlimited

    # Compaction (for compacted topics)
    log.cleaner.enable: true
    log.cleaner.threads: 2
    log.cleaner.dedupe.buffer.size: 134217728  # 128MB
    log.cleaner.min.cleanable.ratio: 0.5
```

### 4.2 Storage Class Selection

```yaml
# High performance storage for Kafka
kafka:
  storage:
    type: persistent-claim
    size: 1Ti
    class: premium-ssd        # Low latency SSD
    deleteClaim: false
```

---

## 5. Network Optimization

### 5.1 Request Sizing

```yaml
kafka:
  config:
    # Message size limits
    message.max.bytes: 10485760            # 10MB max message
    max.request.size: 10485760             # Match message size

    # Replica fetch
    replica.fetch.max.bytes: 10485760

    # Connection limits
    max.connections.per.ip: 100
    max.connections.per.ip.overrides: "10.0.0.0/8:500"
```

### 5.2 Quotas

```yaml
# Client quotas to prevent resource exhaustion
kafkaUsers:
  - name: high-throughput-app
    quotas:
      producerByteRate: 104857600    # 100MB/s
      consumerByteRate: 209715200    # 200MB/s
      requestPercentage: 50          # 50% of broker capacity

  - name: low-priority-app
    quotas:
      producerByteRate: 10485760     # 10MB/s
      consumerByteRate: 20971520     # 20MB/s
      requestPercentage: 10
```

---

## 6. Topic-Level Optimization

### 6.1 Compression Selection

| Data Type | Compression | Ratio | CPU |
|-----------|-------------|-------|-----|
| JSON logs | lz4 | 3-5x | Low |
| Avro/Protobuf | zstd | 5-10x | Medium |
| Binary data | none/lz4 | 1-2x | Low |
| Already compressed | none | 1x | None |

### 6.2 Partition Rebalancing

```bash
# Generate reassignment plan
kubectl exec -n kafka kafka-0 -- bin/kafka-reassign-partitions.sh \
  --bootstrap-server localhost:9092 \
  --topics-to-move-json-file topics.json \
  --broker-list "0,1,2" \
  --generate

# Execute reassignment
kubectl exec -n kafka kafka-0 -- bin/kafka-reassign-partitions.sh \
  --bootstrap-server localhost:9092 \
  --reassignment-json-file reassignment.json \
  --execute \
  --throttle 50000000  # 50MB/s throttle
```

---

## 7. Benchmarking

### 7.1 Producer Benchmark

```bash
kubectl exec -n kafka kafka-0 -- bin/kafka-producer-perf-test.sh \
  --topic perf-test \
  --num-records 1000000 \
  --record-size 1024 \
  --throughput -1 \
  --producer-props \
    bootstrap.servers=localhost:9092 \
    batch.size=65536 \
    linger.ms=5 \
    compression.type=lz4
```

### 7.2 Consumer Benchmark

```bash
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-perf-test.sh \
  --bootstrap-server localhost:9092 \
  --topic perf-test \
  --messages 1000000 \
  --threads 4
```

### 7.3 Expected Results

| Scenario | Throughput | Latency p99 |
|----------|------------|-------------|
| Small messages (1KB) | 500k msg/s | 5ms |
| Large messages (100KB) | 50k msg/s | 20ms |
| Compressed (lz4) | 300k msg/s | 8ms |

---

## 8. Troubleshooting Performance

### 8.1 High Latency Checklist

```bash
# Check broker logs for GC pauses
kubectl logs -n kafka kafka-0 | grep -i "gc pause"

# Check disk I/O
kubectl exec -n kafka kafka-0 -- iostat -x 1 5

# Check network
kubectl exec -n kafka kafka-0 -- netstat -s | grep -i error

# Check replication lag
kubectl exec -n kafka kafka-0 -- bin/kafka-replica-verification.sh \
  --broker-list localhost:9092
```

### 8.2 Consumer Lag Issues

```bash
# Check consumer group status
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --describe --group my-consumer-group

# Reset offsets (if needed)
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --group my-consumer-group \
  --topic my-topic \
  --reset-offsets --to-latest --execute
```

---

## 9. References

- [Kafka Performance](https://kafka.apache.org/documentation/#prodconfig)
- [Strimzi Performance](https://strimzi.io/docs/operators/latest/configuring)
- Base Platform: `etp-argocd-apps/kafka-operator/`
