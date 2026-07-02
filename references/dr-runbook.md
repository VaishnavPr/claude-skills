# Kafka Disaster Recovery Runbook

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Incident Classification

### 1.1 Severity Levels

| Severity | Description | Response Time |
|----------|-------------|---------------|
| P1 - Critical | Complete cluster outage, data loss | 15 min |
| P2 - High | Partial outage, degraded performance | 30 min |
| P3 - Medium | Single component failure, no data loss | 2 hours |
| P4 - Low | Warning conditions, potential issues | 8 hours |

---

## 2. Broker Recovery

### 2.1 Single Broker Down

**Symptoms:**
- `up{job="kafka", instance="kafka-X"}` = 0
- Under-replicated partitions increasing
- Consumer lag growing

**Recovery Steps:**

```bash
# 1. Check broker pod status
kubectl get pods -n kafka -l strimzi.io/name=kafka-kafka

# 2. Check broker logs
kubectl logs -n kafka kafka-kafka-X --tail=100

# 3. Check events
kubectl describe pod -n kafka kafka-kafka-X

# 4. If pod stuck in CrashLoopBackOff
kubectl delete pod -n kafka kafka-kafka-X
# Strimzi will recreate with persistent storage

# 5. Verify broker rejoin
kubectl exec -n kafka kafka-kafka-0 -- bin/kafka-broker-api-versions.sh \
  --bootstrap-server localhost:9092
```

### 2.2 Multiple Brokers Down

**Symptoms:**
- Multiple `up{job="kafka"}` = 0
- Offline partitions > 0
- Producers/consumers failing

**Recovery Steps:**

```bash
# 1. Check cluster quorum
kubectl get kafka kafka -n kafka -o jsonpath='{.status.conditions}'

# 2. If ZooKeeper mode - check ZK status
kubectl get pods -n kafka -l strimzi.io/name=kafka-zookeeper

# 3. If KRaft mode - check controller status
kubectl get pods -n kafka -l strimzi.io/name=kafka-controller

# 4. Rolling restart if needed
kubectl annotate kafka kafka -n kafka strimzi.io/manual-rolling-update="true"

# 5. Monitor recovery
watch kubectl get pods -n kafka
```

---

## 3. Data Recovery

### 3.1 Topic Data Loss

**Symptoms:**
- Partition offline
- Consumer offset beyond log end
- Missing messages

**Recovery Steps:**

```bash
# 1. Check topic status
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic affected-topic

# 2. Check log directories
kubectl exec -n kafka kafka-0 -- bin/kafka-log-dirs.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic-list affected-topic

# 3. If replica available - force leader election
kubectl exec -n kafka kafka-0 -- bin/kafka-leader-election.sh \
  --bootstrap-server localhost:9092 \
  --election-type PREFERRED \
  --topic affected-topic

# 4. If no replica available - unclean leader election (DATA LOSS)
kubectl exec -n kafka kafka-0 -- bin/kafka-leader-election.sh \
  --bootstrap-server localhost:9092 \
  --election-type UNCLEAN \
  --topic affected-topic
```

### 3.2 Consumer Offset Recovery

```bash
# 1. List consumer groups
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --list

# 2. Check consumer group state
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --describe --group my-consumer-group

# 3. Reset to earliest (replay all messages)
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --group my-consumer-group \
  --topic my-topic \
  --reset-offsets --to-earliest --execute

# 4. Reset to specific timestamp
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --group my-consumer-group \
  --topic my-topic \
  --reset-offsets --to-datetime 2024-01-15T10:00:00.000 --execute

# 5. Reset to latest (skip old messages)
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --group my-consumer-group \
  --topic my-topic \
  --reset-offsets --to-latest --execute
```

---

## 4. Replication Issues

### 4.1 Under-Replicated Partitions

**Symptoms:**
- `kafka_server_replicamanager_underreplicatedpartitions` > 0
- ISR shrinking

**Recovery Steps:**

```bash
# 1. Identify affected partitions
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --under-replicated-partitions

# 2. Check replica status
kubectl exec -n kafka kafka-0 -- bin/kafka-replica-verification.sh \
  --broker-list kafka-kafka-0.kafka-kafka-brokers:9092

# 3. Check for disk issues
kubectl exec -n kafka kafka-0 -- df -h /var/lib/kafka/data

# 4. Check for network issues
kubectl exec -n kafka kafka-0 -- ping kafka-kafka-1.kafka-kafka-brokers

# 5. Force preferred leader election
kubectl exec -n kafka kafka-0 -- bin/kafka-leader-election.sh \
  --bootstrap-server localhost:9092 \
  --election-type PREFERRED \
  --all-topic-partitions
```

### 4.2 ISR Shrink/Expand

```bash
# Monitor ISR changes
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic my-topic | grep Isr

# Check replication lag
kubectl exec -n kafka kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --describe --group __replica-fetcher
```

---

## 5. Storage Expansion

### 5.1 Disk Space Low

**Symptoms:**
- `kubelet_volume_stats_available_bytes` < 20%
- Log retention failing

**Immediate Mitigation:**

```bash
# 1. Check disk usage per topic
kubectl exec -n kafka kafka-0 -- bin/kafka-log-dirs.sh \
  --bootstrap-server localhost:9092 \
  --describe

# 2. Reduce retention on large topics
kubectl exec -n kafka kafka-0 -- bin/kafka-configs.sh \
  --bootstrap-server localhost:9092 \
  --alter --entity-type topics --entity-name large-topic \
  --add-config retention.ms=86400000  # 1 day

# 3. Delete old segments manually
kubectl exec -n kafka kafka-0 -- bin/kafka-delete-records.sh \
  --bootstrap-server localhost:9092 \
  --offset-json-file delete-records.json
```

**Storage Expansion:**

```yaml
# Edit Kafka CR to increase storage
# NOTE: Storage class must support expansion
kubectl patch kafka kafka -n kafka --type='json' -p='[
  {"op": "replace", "path": "/spec/kafka/storage/size", "value": "2Ti"}
]'
```

---

## 6. Network Issues

### 6.1 Client Connection Failures

**Symptoms:**
- `NoBrokersAvailable` errors
- Connection timeouts

**Troubleshooting:**

```bash
# 1. Verify DNS resolution
kubectl run -n kafka debug --rm -it --image=busybox -- \
  nslookup kafka-kafka-bootstrap.kafka.svc

# 2. Test connectivity
kubectl run -n kafka debug --rm -it --image=busybox -- \
  nc -zv kafka-kafka-bootstrap.kafka.svc 9092

# 3. Check network policies
kubectl get networkpolicies -n kafka

# 4. Verify service endpoints
kubectl get endpoints -n kafka kafka-kafka-bootstrap
```

### 6.2 Inter-Broker Communication

```bash
# Test broker-to-broker connectivity
kubectl exec -n kafka kafka-0 -- \
  nc -zv kafka-kafka-1.kafka-kafka-brokers.kafka.svc 9091

# Check cluster metadata
kubectl exec -n kafka kafka-0 -- bin/kafka-metadata.sh \
  --snapshot /var/lib/kafka/data/__cluster_metadata-0/*.log \
  --command "cat"
```

---

## 7. ZooKeeper Issues (Legacy)

### 7.1 ZooKeeper Quorum Loss

**Recovery Steps:**

```bash
# 1. Check ZK status
kubectl exec -n kafka kafka-zookeeper-0 -- \
  bin/zookeeper-shell.sh localhost:2181 <<< "stat"

# 2. Check ZK logs
kubectl logs -n kafka kafka-zookeeper-0 --tail=100

# 3. Rolling restart ZK
kubectl rollout restart statefulset/kafka-zookeeper -n kafka

# 4. Verify quorum
kubectl exec -n kafka kafka-zookeeper-0 -- \
  echo "srvr" | nc localhost:2181
```

---

## 8. Emergency Procedures

### 8.1 Emergency Stop

```bash
# Scale down consumers first
kubectl scale deployment my-consumer --replicas=0

# Scale down producers
kubectl scale deployment my-producer --replicas=0

# If necessary, stop Kafka (CAUTION)
kubectl scale kafka kafka -n kafka --replicas=0
```

### 8.2 Emergency Topic Deletion

```bash
# Mark topic for deletion
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --delete --topic emergency-delete-topic

# Verify deletion
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --list | grep emergency-delete-topic
```

### 8.3 Cluster Rebuild (Last Resort)

```bash
# 1. Backup topic configurations
kubectl exec -n kafka kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe > topics-backup.txt

# 2. Delete Kafka CR
kubectl delete kafka kafka -n kafka

# 3. Delete PVCs (DATA LOSS)
kubectl delete pvc -n kafka -l strimzi.io/name=kafka-kafka

# 4. Recreate cluster
kubectl apply -f kafka-cr.yaml

# 5. Recreate topics
kubectl apply -f kafka-topics.yaml
```

---

## 9. Post-Incident

### 9.1 Validation Checklist

- [ ] All brokers online
- [ ] No under-replicated partitions
- [ ] Consumer lag normal
- [ ] Producer/consumer applications healthy
- [ ] Monitoring alerts cleared
- [ ] Incident documented

### 9.2 Post-Mortem Template

```markdown
## Incident Report

**Date:**
**Duration:**
**Severity:**
**Impact:**

### Timeline
- HH:MM - Alert triggered
- HH:MM - Incident acknowledged
- HH:MM - Root cause identified
- HH:MM - Fix applied
- HH:MM - Incident resolved

### Root Cause

### Resolution

### Action Items
- [ ]
```

---

## 10. References

- [Strimzi Operations](https://strimzi.io/docs/operators/latest/deploying#assembly-deployment-operations-str)
- [Kafka Operations](https://kafka.apache.org/documentation/#operations)
- Base Platform: `etp-argocd-apps/kafka-operator/`
