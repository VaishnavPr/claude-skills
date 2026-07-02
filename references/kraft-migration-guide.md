# KRaft Migration Guide

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Overview

KRaft (Kafka Raft) replaces ZooKeeper as Kafka's metadata management system, providing:
- Simplified architecture (no ZooKeeper dependency)
- Faster controller failover
- Better scalability
- Reduced operational complexity

### Current State
| Environment | Mode | Status |
|-------------|------|--------|
| Development | KRaft | Available |
| Staging | ZooKeeper | Migration candidate |
| Production | ZooKeeper | Plan for migration |

---

## 2. Prerequisites

### 2.1 Version Requirements

```yaml
# Minimum versions for KRaft
kafka:
  version: 3.6.0  # KRaft production-ready
strimziOperator:
  version: 0.38.0  # Full KRaft support
```

### 2.2 Pre-Migration Checklist

- [ ] Kafka version ≥ 3.6.0
- [ ] Strimzi Operator ≥ 0.38.0
- [ ] All clients support KRaft (no ZooKeeper direct connections)
- [ ] Backup of all topic configurations
- [ ] Monitoring dashboards updated
- [ ] Rollback plan documented

---

## 3. Migration Steps

### 3.1 Phase 1: Enable Mixed Mode

```yaml
# kafka-overlay-values.yaml
kafka:
  config:
    # Enable migration mode
    inter.broker.protocol.version: "3.6"
    log.message.format.version: "3.6"

  # Keep ZooKeeper during transition
  zookeeper:
    replicas: 3
```

### 3.2 Phase 2: Deploy KRaft Controllers

```yaml
# Add KRaft controllers alongside ZooKeeper
kafka:
  kraft:
    enabled: true
    controllerReplicas: 3
    controllerStorage:
      size: 10Gi
      class: premium-rwo
```

### 3.3 Phase 3: Migrate Metadata

```bash
# Trigger metadata migration (Strimzi handles automatically)
# Monitor migration progress
kubectl get kafka kafka -n kafka -o jsonpath='{.status.conditions[?(@.type=="KRaftMigration")].status}'
```

### 3.4 Phase 4: Remove ZooKeeper

```yaml
# After successful migration
kafka:
  kraft:
    enabled: true
    controllerReplicas: 3
  zookeeper:
    replicas: 0  # Remove ZooKeeper
```

---

## 4. Configuration Changes

### 4.1 ZooKeeper Mode (Before)

```yaml
kafka:
  replicas: 3
  listeners:
    - name: plain
      port: 9092
      type: internal
  zookeeper:
    replicas: 3
    storage:
      size: 10Gi
```

### 4.2 KRaft Mode (After)

```yaml
kafka:
  kraft:
    enabled: true
  replicas: 3
  listeners:
    - name: plain
      port: 9092
      type: internal
  controller:
    replicas: 3
    storage:
      size: 10Gi
```

---

## 5. Monitoring During Migration

### 5.1 Key Metrics

| Metric | Normal | Alert |
|--------|--------|-------|
| `kafka_controller_active_controller_count` | 1 | ≠ 1 |
| `kafka_controller_offline_partitions_count` | 0 | > 0 |
| `kafka_server_under_replicated_partitions` | 0 | > 0 |

### 5.2 Health Checks

```bash
# Check controller status
kubectl exec -n kafka kafka-0 -- bin/kafka-metadata.sh \
  --snapshot /var/lib/kafka/data/__cluster_metadata-0/00000000000000000000.log \
  --command "cat"

# Verify broker registration
kubectl exec -n kafka kafka-0 -- bin/kafka-broker-api-versions.sh \
  --bootstrap-server localhost:9092
```

---

## 6. Rollback Procedure

### 6.1 If Migration Fails

```yaml
# Revert to ZooKeeper mode
kafka:
  kraft:
    enabled: false
  zookeeper:
    replicas: 3
```

### 6.2 Data Recovery

```bash
# Restore from backup if needed
kubectl apply -f kafka-topics-backup.yaml
```

---

## 7. Post-Migration Validation

### 7.1 Functional Tests

```bash
# Produce test message
kubectl exec -n kafka kafka-0 -- bin/kafka-console-producer.sh \
  --bootstrap-server localhost:9092 \
  --topic test-topic <<< "test-message"

# Consume test message
kubectl exec -n kafka kafka-0 -- bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic test-topic \
  --from-beginning \
  --max-messages 1
```

### 7.2 Update Client Configurations

No client changes required - bootstrap servers remain the same:
```
kafka-kafka-bootstrap.kafka.svc.cluster.local:9092
```

---

## 8. Timeline Recommendation

| Phase | Duration | Activities |
|-------|----------|------------|
| Preparation | 1 sprint | Version upgrades, testing |
| Dev Migration | 1 day | Migrate dev environment |
| Staging Migration | 1 week | Migrate with monitoring |
| Production Migration | 2 weeks | Staged rollout per DC |

---

## 9. References

- [Strimzi KRaft Documentation](https://strimzi.io/docs/operators/latest/deploying#deploying-kraft-str)
- [KIP-500: Replace ZooKeeper](https://cwiki.apache.org/confluence/display/KAFKA/KIP-500)
- Base Platform: `etp-argocd-apps/kafka-operator/`
