# Kafka Security Hardening

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Authentication

### 1.1 SASL/SCRAM (Recommended)

```yaml
# kafka-overlay-values.yaml
kafka:
  authentication:
    type: scram-sha-512
  listeners:
    - name: tls
      port: 9093
      type: internal
      tls: true
      authentication:
        type: scram-sha-512
```

### 1.2 User Management

```yaml
# Create Kafka user with SCRAM credentials
kafkaUsers:
  - name: my-app-user
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: topic
            name: my-events
            patternType: literal
          operations: ["Read", "Describe"]
          host: "*"
```

### 1.3 mTLS Authentication

```yaml
kafka:
  listeners:
    - name: mtls
      port: 9094
      type: internal
      tls: true
      authentication:
        type: tls
  authorization:
    type: simple  # Use ACLs with client certificates
```

---

## 2. Authorization (ACLs)

### 2.1 Producer ACLs

```yaml
kafkaUsers:
  - name: producer-app
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: topic
            name: events-
            patternType: prefix  # All topics starting with events-
          operations: ["Write", "Describe", "Create"]
          host: "*"
        - resource:
            type: transactionalId
            name: producer-app-
            patternType: prefix
          operations: ["Write", "Describe"]
          host: "*"
```

### 2.2 Consumer ACLs

```yaml
kafkaUsers:
  - name: consumer-app
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: topic
            name: events-
            patternType: prefix
          operations: ["Read", "Describe"]
          host: "*"
        - resource:
            type: group
            name: consumer-app-group
            patternType: literal
          operations: ["Read", "Describe"]
          host: "*"
```

### 2.3 Admin ACLs

```yaml
kafkaUsers:
  - name: admin-user
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: cluster
            name: kafka-cluster
          operations: ["All"]
          host: "*"
        - resource:
            type: topic
            name: "*"
            patternType: literal
          operations: ["All"]
          host: "*"
```

### 2.4 ACL Reference

| Operation | Resource Types | Description |
|-----------|---------------|-------------|
| Read | Topic, Group | Consume messages |
| Write | Topic, TransactionalId | Produce messages |
| Create | Topic, Cluster | Create topics |
| Delete | Topic, Group | Delete topics/groups |
| Alter | Topic, Cluster | Modify configurations |
| Describe | All | View metadata |
| All | All | Full access |

---

## 3. TLS Configuration

### 3.1 Broker TLS

```yaml
kafka:
  listeners:
    - name: tls
      port: 9093
      type: internal
      tls: true
      configuration:
        brokerCertChainAndKey:
          secretName: kafka-broker-tls
          certificate: tls.crt
          key: tls.key
```

### 3.2 Custom CA Certificate

```yaml
kafka:
  config:
    ssl.client.auth: required  # For mTLS
  listeners:
    - name: tls
      port: 9093
      type: internal
      tls: true
      configuration:
        brokerCertChainAndKey:
          secretName: kafka-broker-cert
          certificate: tls.crt
          key: tls.key
        trustedCertificates:
          - secretName: kafka-ca-cert
            certificate: ca.crt
```

### 3.3 Client TLS Configuration

```python
# Python client with TLS
producer_config = {
    'bootstrap.servers': 'kafka-kafka-bootstrap.kafka.svc:9093',
    'security.protocol': 'SASL_SSL',
    'ssl.ca.location': '/etc/kafka/certs/ca.crt',

    # For mTLS (optional)
    'ssl.certificate.location': '/etc/kafka/certs/client.crt',
    'ssl.key.location': '/etc/kafka/certs/client.key',
    'ssl.key.password': os.getenv('SSL_KEY_PASSWORD'),
}
```

---

## 4. Network Security

### 4.1 Network Policies

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: kafka-access
  namespace: kafka
spec:
  podSelector:
    matchLabels:
      strimzi.io/name: kafka-kafka
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kafka-access: "true"
        - podSelector:
            matchLabels:
              app: kafka-client
      ports:
        - protocol: TCP
          port: 9092
        - protocol: TCP
          port: 9093
```

### 4.2 Listener Security

```yaml
kafka:
  listeners:
    # Internal only - no external exposure
    - name: plain
      port: 9092
      type: internal
      tls: false
      authentication:
        type: scram-sha-512

    # TLS with authentication
    - name: tls
      port: 9093
      type: internal
      tls: true
      authentication:
        type: scram-sha-512

    # External (if needed) - always with TLS
    - name: external
      port: 9094
      type: loadbalancer
      tls: true
      authentication:
        type: scram-sha-512
      configuration:
        bootstrap:
          annotations:
            service.beta.kubernetes.io/load-balancer-internal: "true"
```

---

## 5. Secret Management

### 5.1 KMI Integration

```yaml
# External secrets for Kafka credentials
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: kafka-user-credentials
  namespace: my-app
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: kmi-secret-store
    kind: ClusterSecretStore
  target:
    name: kafka-user-credentials
  data:
    - secretKey: username
      remoteRef:
        key: kafka/my-app-user
        property: username
    - secretKey: password
      remoteRef:
        key: kafka/my-app-user
        property: password
```

### 5.2 Secret Rotation

```yaml
# Strimzi handles credential rotation
kafka:
  authentication:
    type: scram-sha-512
  config:
    # Password rotation without downtime
    connections.max.reauth.ms: 3600000  # Force reauth every hour
```

---

## 6. Audit Logging

### 6.1 Enable Audit Logs

```yaml
kafka:
  config:
    # Log all authorization decisions
    authorizer.class.name: kafka.security.authorizer.AclAuthorizer
    allow.everyone.if.no.acl.found: false

  logging:
    type: inline
    loggers:
      kafka.authorizer.logger: INFO
      kafka.request.logger: WARN
```

### 6.2 Log Format

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "principal": "User:my-app-user",
  "operation": "Write",
  "resource": "Topic:events-v1",
  "result": "ALLOWED",
  "host": "10.0.0.50"
}
```

---

## 7. Security Checklist

### 7.1 Development
- [ ] SASL/SCRAM authentication enabled
- [ ] Basic ACLs configured
- [ ] TLS optional

### 7.2 Staging
- [ ] SASL/SCRAM authentication required
- [ ] Per-application ACLs
- [ ] TLS enabled for all listeners
- [ ] Network policies applied

### 7.3 Production
- [ ] SASL/SCRAM with strong passwords (32+ chars)
- [ ] Least-privilege ACLs per application
- [ ] TLS required on all listeners
- [ ] mTLS for sensitive topics
- [ ] Network policies enforced
- [ ] Audit logging enabled
- [ ] Secret rotation configured
- [ ] No `allow.everyone.if.no.acl.found`

---

## 8. Common Security Patterns

### 8.1 Read-Only Analytics User

```yaml
kafkaUsers:
  - name: analytics-reader
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: topic
            name: "*"
            patternType: literal
          operations: ["Read", "Describe"]
          host: "*"
        - resource:
            type: group
            name: analytics-
            patternType: prefix
          operations: ["Read", "Describe"]
          host: "*"
```

### 8.2 Dedicated Topic Owner

```yaml
kafkaUsers:
  - name: orders-service
    authentication:
      type: scram-sha-512
    authorization:
      type: simple
      acls:
        - resource:
            type: topic
            name: orders-
            patternType: prefix
          operations: ["All"]
          host: "*"
        - resource:
            type: group
            name: orders-service-
            patternType: prefix
          operations: ["All"]
          host: "*"
```

---

## 9. References

- [Strimzi Security](https://strimzi.io/docs/operators/latest/configuring#assembly-security-str)
- [Kafka Security](https://kafka.apache.org/documentation/#security)
- Base Platform: `etp-argocd-apps/kafka-operator/`
