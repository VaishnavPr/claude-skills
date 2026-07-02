# ClickHouse Security Configuration

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2)

---

## 1. User Role Patterns

### 1.1 Read-Only User (Grafana, Monitoring)

```yaml
grafana-datasource:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  profile: readonly
  namespacedSecret: true
```

**Profile settings:**
```yaml
readonly/allow_experimental_analyzer: 0
readonly/constraints/max_execution_time/changeable_in_readonly: ""
readonly/readonly: 1
```

### 1.2 Restricted User (Application Backend)

```yaml
ail-backend-piquillo:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  grantPrivileges:
    - "GRANT SHOW, SELECT ON ailabeling.*"
  profile: restricted
```

**Restricted profile:**
```yaml
restricted/max_execution_time: 180  # 3 minutes
restricted/allow_experimental_analyzer: 0
```

### 1.3 Write User (Data Fetcher/Ingestion)

```yaml
ail-datafetcher:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  grantPrivileges:
    - "GRANT SHOW, SELECT, INSERT, ALTER, CREATE ON ailabeling.*"
  profile: restricted
```

### 1.4 Advanced Analytics User (ML Workloads)

```yaml
ail-mlops:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  grantPrivileges:
    - "GRANT SHOW, SELECT, INSERT, ALTER, CREATE ON ailabeling.*"
    - "GRANT CREATE TEMPORARY TABLE, S3 ON *.*"
  profile: detection
```

**Detection profile (high memory):**
```yaml
detection/max_memory_usage: 107374182400  # 100GB
```

### 1.5 Operational User (Optimize, Backup)

```yaml
clickhouse-optimize:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  grantPrivileges:
    - "GRANT SHOW, SELECT, OPTIMIZE ON etp_reports.*"
    - "GRANT SHOW, SELECT ON system.*"
    - "GRANT REMOTE, CLUSTER ON *.*"
```

---

## 2. TLS Configuration

### 2.1 Cipher Suite Optimization (AMD EPYC)

```yaml
tls:
  enabled: true
  verification: relaxed  # 'strict', 'relaxed', or 'none'
  ciphers:
    - TLS_AES_128_GCM_SHA256        # Fastest on AMD EPYC
    - ECDHE-ECDSA-AES128-GCM-SHA256
    - ECDHE-RSA-AES128-GCM-SHA256
    - TLS_AES_256_GCM_SHA384
    - ECDHE-ECDSA-AES256-GCM-SHA384
    - ECDHE-RSA-AES256-GCM-SHA384
  disabledProtocols:
    - sslv2
    - sslv3
    - tlsv1
    - tlsv1_1
```

**Why this order:** AES-128 has lower CPU overhead than AES-256 with similar security on modern CPUs.

### 2.2 Port Configuration

| Port | Protocol | Production | Development |
|------|----------|------------|-------------|
| 8123 | HTTP | Disabled | Enabled |
| 8443 | HTTPS | Enabled | Enabled |
| 9000 | TCP | Disabled | Enabled |
| 9440 | TCP+TLS | Enabled | Enabled |

---

## 3. Network Access Control

### 3.1 IP-Based Restrictions

```yaml
# Kubernetes internal network only
ip:
  - "10.0.0.1/8"    # Pod network
  - "127.0.0.1"     # Localhost

# Specific VPC/subnet
ip:
  - "172.16.0.0/12"
  - "192.168.1.0/24"
```

### 3.2 Network Policies (Kubernetes)

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: clickhouse-ingress
  namespace: clickhouse
spec:
  podSelector:
    matchLabels:
      app: clickhouse
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ail-backend
        - namespaceSelector:
            matchLabels:
              name: monitoring
      ports:
        - protocol: TCP
          port: 8443
```

---

## 4. Secret Management

### 4.1 KMI Integration (Akamai)

```yaml
kmi:
  enabled: true
  secretsMountPath: /var/run/kmi-secrets
  secretProviderClassName: akamai-kmi-spc
```

### 4.2 Volume Mount Pattern

```yaml
volumeMounts:
  - name: secrets-provider-kmi
    mountPath: /var/run/kmi-secrets
    readOnly: true

volumes:
  - name: secrets-provider-kmi
    csi:
      driver: secrets-store.csi.k8s.io
      readOnly: true
      volumeAttributes:
        secretProviderClass: akamai-kmi-spc
```

### 4.3 Namespaced Secrets

```yaml
# User password secret replicated to application namespace
additionalUsers:
  api-readonly:
    namespacedSecret: true  # Creates secret in same namespace
```

---

## 5. Best Practices

### DO:
- Enable TLS in production (`tls.enabled: true`)
- Use profile-based resource limits
- Restrict IP ranges per user
- Use `namespacedSecret: true` for cross-namespace access
- Rotate passwords quarterly
- Use different credentials per environment

### DON'T:
- Disable TLS in production
- Grant `*.*` privileges unless necessary
- Store passwords in plaintext
- Use the `default` user for applications
- Share credentials between services

---

## 6. Audit Configuration

```yaml
# Query logging for audit
defaultProfiles:
  default/log_queries: 1
  default/log_query_threads: 1

# System tables retention
tableRetention:
  query_log:
    database: system
    ttlDays: 30
```

---

## 7. References

- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
- KMI Documentation: Internal Confluence
- [ClickHouse Security Guide](https://clickhouse.com/docs/en/operations/security)
