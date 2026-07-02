# Kafka Resource Calculator

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Capacity Planning Formulas

### 1.1 Broker Count

```python
def calculate_broker_count(
    peak_throughput_mb_s: float,
    per_broker_throughput_mb_s: float = 100,
    replication_factor: int = 3,
    headroom_percent: float = 0.3
) -> int:
    """
    Calculate minimum broker count.

    Args:
        peak_throughput_mb_s: Expected peak throughput in MB/s
        per_broker_throughput_mb_s: Throughput per broker (conservative: 100MB/s)
        replication_factor: Number of replicas
        headroom_percent: Capacity headroom for bursts

    Returns:
        Recommended broker count
    """
    write_amplification = replication_factor
    effective_throughput = peak_throughput_mb_s * write_amplification
    base_brokers = effective_throughput / per_broker_throughput_mb_s
    with_headroom = base_brokers * (1 + headroom_percent)
    return max(3, int(with_headroom) + 1)

# Example: 50 MB/s peak, RF=3
brokers = calculate_broker_count(50)  # Result: 3 (minimum)
```

### 1.2 Storage Requirements

```python
def calculate_storage(
    daily_ingest_gb: float,
    retention_days: int,
    replication_factor: int = 3,
    compression_ratio: float = 0.5,
    overhead_percent: float = 0.2
) -> dict:
    """
    Calculate storage requirements.

    Returns:
        Dict with total and per-broker storage in GB
    """
    raw_storage = daily_ingest_gb * retention_days
    compressed = raw_storage * compression_ratio
    replicated = compressed * replication_factor
    with_overhead = replicated * (1 + overhead_percent)

    return {
        'total_gb': int(with_overhead),
        'per_broker_gb': int(with_overhead / 3),  # Assuming 3 brokers
        'recommended_disk': f"{int(with_overhead / 3 * 1.5)}Gi"
    }

# Example: 100GB/day, 7 days retention, RF=3
storage = calculate_storage(100, 7)
# Result: {'total_gb': 1260, 'per_broker_gb': 420, 'recommended_disk': '630Gi'}
```

### 1.3 Memory Requirements

```python
def calculate_memory(
    partition_count: int,
    replica_count: int = 3,
    segment_size_mb: int = 1024,
    page_cache_ratio: float = 0.25
) -> dict:
    """
    Calculate JVM heap and total memory requirements.
    """
    # Heap for metadata: ~1MB per 1000 partitions
    heap_for_partitions = (partition_count * replica_count) / 1000
    base_heap_gb = max(4, min(6, heap_for_partitions))

    # Page cache for recent segments
    active_segments = partition_count * replica_count
    page_cache_gb = (active_segments * segment_size_mb * page_cache_ratio) / 1024

    total_memory_gb = base_heap_gb + page_cache_gb + 2  # 2GB OS overhead

    return {
        'heap_gb': int(base_heap_gb),
        'page_cache_gb': int(page_cache_gb),
        'total_memory_gb': int(total_memory_gb),
        'recommended_limit': f"{int(total_memory_gb * 1.2)}Gi"
    }

# Example: 100 partitions
memory = calculate_memory(100)
# Result: {'heap_gb': 4, 'page_cache_gb': 25, 'total_memory_gb': 31, 'recommended_limit': '37Gi'}
```

### 1.4 CPU Requirements

```python
def calculate_cpu(
    throughput_mb_s: float,
    compression_enabled: bool = True,
    ssl_enabled: bool = True
) -> dict:
    """
    Calculate CPU requirements.
    """
    base_cpu = throughput_mb_s / 50  # 1 core per 50MB/s

    if compression_enabled:
        base_cpu *= 1.3  # 30% overhead for compression
    if ssl_enabled:
        base_cpu *= 1.2  # 20% overhead for SSL

    return {
        'cores': max(2, int(base_cpu)),
        'recommended_request': f"{max(1000, int(base_cpu * 1000))}m",
        'recommended_limit': f"{max(2, int(base_cpu * 1.5))}"
    }

# Example: 100 MB/s with compression and SSL
cpu = calculate_cpu(100)
# Result: {'cores': 4, 'recommended_request': '4000m', 'recommended_limit': '6'}
```

---

## 2. Environment Sizing Templates

### 2.1 Development

```yaml
# Low throughput, minimal resources
kafka:
  replicas: 3
  resources:
    requests:
      cpu: 500m
      memory: 2Gi
    limits:
      cpu: 2
      memory: 4Gi
  storage:
    size: 50Gi
  config:
    num.partitions: 3
    default.replication.factor: 2
    min.insync.replicas: 1
```

### 2.2 Staging

```yaml
# Medium throughput, production-like
kafka:
  replicas: 3
  resources:
    requests:
      cpu: 2
      memory: 8Gi
    limits:
      cpu: 4
      memory: 16Gi
  storage:
    size: 200Gi
  config:
    num.partitions: 6
    default.replication.factor: 3
    min.insync.replicas: 2
```

### 2.3 Production (Standard)

```yaml
# High throughput, full redundancy
kafka:
  replicas: 5
  resources:
    requests:
      cpu: 4
      memory: 32Gi
    limits:
      cpu: 8
      memory: 48Gi
  storage:
    size: 1Ti
  config:
    num.partitions: 12
    default.replication.factor: 3
    min.insync.replicas: 2
```

### 2.4 Production (High Performance)

```yaml
# Very high throughput
kafka:
  replicas: 9
  resources:
    requests:
      cpu: 8
      memory: 64Gi
    limits:
      cpu: 16
      memory: 96Gi
  storage:
    size: 2Ti
    class: premium-ssd  # Low latency storage
  config:
    num.partitions: 24
    default.replication.factor: 3
    min.insync.replicas: 2
    num.io.threads: 16
    num.network.threads: 8
```

---

## 3. Partition Calculator

### 3.1 Topic Partitioning

```python
def calculate_topic_partitions(
    target_throughput_mb_s: float,
    message_size_kb: float = 1,
    consumer_count: int = 1,
    max_partition_throughput_mb_s: float = 10
) -> int:
    """
    Calculate optimal partition count for a topic.
    """
    # Throughput-based
    throughput_partitions = target_throughput_mb_s / max_partition_throughput_mb_s

    # Consumer parallelism
    consumer_partitions = consumer_count

    # Use larger of the two
    optimal = max(throughput_partitions, consumer_partitions)

    # Round up to power of 2 (optional, for key distribution)
    import math
    power_of_2 = 2 ** math.ceil(math.log2(optimal))

    return max(3, min(48, power_of_2))

# Example: 20 MB/s, 6 consumers
partitions = calculate_topic_partitions(20, consumer_count=6)
# Result: 8
```

### 3.2 Consumer Scaling

```python
def calculate_consumer_count(
    partition_count: int,
    processing_time_ms: float,
    target_latency_ms: float = 1000,
    batch_size: int = 100
) -> int:
    """
    Calculate consumer count for target latency.
    """
    messages_per_second = 1000 / processing_time_ms
    batch_time_ms = batch_size * processing_time_ms

    if batch_time_ms <= target_latency_ms:
        return 1

    consumers_needed = batch_time_ms / target_latency_ms
    return min(partition_count, int(consumers_needed) + 1)

# Example: 12 partitions, 50ms per message, 500ms target
consumers = calculate_consumer_count(12, 50, 500)
# Result: 10
```

---

## 4. ZooKeeper / KRaft Sizing

### 4.1 ZooKeeper (Legacy)

```yaml
zookeeper:
  replicas: 3  # Always odd number
  resources:
    requests:
      cpu: 500m
      memory: 1Gi
    limits:
      cpu: 1
      memory: 2Gi
  storage:
    size: 10Gi
```

### 4.2 KRaft Controllers

```yaml
kraft:
  controllerReplicas: 3  # Odd number
  controllerResources:
    requests:
      cpu: 500m
      memory: 2Gi
    limits:
      cpu: 2
      memory: 4Gi
  controllerStorage:
    size: 10Gi
```

---

## 5. Network Bandwidth

### 5.1 Calculator

```python
def calculate_network_bandwidth(
    throughput_mb_s: float,
    replication_factor: int = 3,
    consumer_ratio: float = 2.0
) -> dict:
    """
    Calculate network bandwidth requirements.

    Args:
        consumer_ratio: Read/write ratio (2.0 = 2x consumers per producer)
    """
    # Ingress: producer traffic + replication
    ingress_mb_s = throughput_mb_s * replication_factor

    # Egress: consumer traffic
    egress_mb_s = throughput_mb_s * consumer_ratio

    return {
        'ingress_mb_s': ingress_mb_s,
        'egress_mb_s': egress_mb_s,
        'total_mb_s': ingress_mb_s + egress_mb_s,
        'recommended_nic': '10Gbps' if (ingress_mb_s + egress_mb_s) > 500 else '1Gbps'
    }

# Example: 100 MB/s writes, RF=3, 2x consumers
network = calculate_network_bandwidth(100)
# Result: {'ingress_mb_s': 300, 'egress_mb_s': 200, 'total_mb_s': 500, 'recommended_nic': '1Gbps'}
```

---

## 6. Quick Reference

### 6.1 Sizing Guidelines

| Throughput | Brokers | CPU/Broker | Memory/Broker | Storage/Broker |
|------------|---------|------------|---------------|----------------|
| < 10 MB/s | 3 | 2 | 8Gi | 100Gi |
| 10-50 MB/s | 3-5 | 4 | 16Gi | 500Gi |
| 50-200 MB/s | 5-9 | 8 | 32Gi | 1Ti |
| > 200 MB/s | 9+ | 16 | 64Gi | 2Ti |

### 6.2 Partition Guidelines

| Messages/sec | Partitions | Notes |
|--------------|------------|-------|
| < 1000 | 3-6 | Minimum for HA |
| 1000-10000 | 6-12 | Standard workload |
| 10000-100000 | 12-24 | High throughput |
| > 100000 | 24-48 | Very high throughput |

---

## 7. References

- [Kafka Performance Tuning](https://kafka.apache.org/documentation/#prodconfig)
- [Strimzi Cluster Sizing](https://strimzi.io/docs/operators/latest/configuring#con-common-configuration-resources-reference)
- Base Platform: `etp-argocd-apps/kafka-operator/`
