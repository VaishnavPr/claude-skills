# EAA OpenSearch Index Guide

Full reference for all index families across all clusters, with confirmed field names from live data.

---

## Cluster Info

### Stage Alpha (MCP)
- **API**: `https://opensearch-alpha.stage.linode.akamai-access.com`
- **Dashboard**: `https://opensearch-alpha-dashboard.stage.linode.akamai-access.com`
- **Status**: green, 18 nodes (12 data), ~3515 primary shards

### Portal SQA shared (curl)
- **OSD Proxy**: `https://kibana.sqa-shared.akamaiportal.cloud/internal/search/opensearch`
- **Dashboard**: `https://kibana.sqa-shared.akamaiportal.cloud`
- **Auth**: mTLS cert (`~/.certs/<username>.crt`) + Chrome SAML `security_authentication` cookie
- **Chrome cookie host pattern**: `%sqa-shared.akamaiportal%`

### Portal SQA2 (curl)
- **OSD Proxy**: `https://kibana.sqa2.akamaiportal.cloud/internal/search/opensearch`
- **Dashboard**: `https://kibana.sqa2.akamaiportal.cloud`
- **Auth**: same mTLS cert as portal shared + Chrome SAML `security_authentication` cookie
- **Chrome cookie host pattern**: `%sqa2.akamaiportal%`
- **Apps on this cluster**: `crux`, `leo`, `zt` — filter by `pulsar_app` field
- **Key fields confirmed**: `level`, `message`, `contextMap.http.path`, `contextMap.identityId`, `pulsar_app`, `@timestamp`
- **ZT note**: filter `pulsar_app:zt` AND negate `pulsar_app:zt-jobs` (separate background job service)

### Production (curl via OSD proxy)
- **OSD Proxy**: `https://logs.go.akamai-access.com/internal/search/opensearch`
- **Dashboard**: `https://logs.go.akamai-access.com`
- **OSD Version**: `2.19.0`
- **Scale**: ~92.7 billion documents, 4,390 shards
- **Auth**: BubbleIdP SSO cookies (`BubbleAppCookie` + `security_authentication`) + Chrome User-Agent header required
- **Note**: `hits.total` returns a plain integer (not `{"value": N}`)

---

## access-logs-*

**Content**: User access log entries — one per request/auth event per application.

**Size warning**: Each index is ~300 GB (stage) / much larger (prod). Always filter by time range.

**Key fields** (confirmed on both stage alpha and prod):

| Field | Type | Description | Stage | Prod |
|---|---|---|---|---|
| `@timestamp` | date | Log ingestion timestamp (use for time range filters) | ✅ | ✅ |
| `date` | date | Original event timestamp | ✅ | ✅ |
| `app` | keyword | Application FQDN (e.g. `myapp.login.go.akamai-access.com`) | ✅ | ✅ |
| `tnid` | keyword | Tenant short ID (e.g. `pjld3725`) | ✅ | ✅ |
| `pname` | keyword | Partner/tenant name (e.g. `Akamai`) | ✅ | ✅ |
| `idp.uid` | keyword | Authenticated user identity (e.g. `"sumeetg"`) | ✅ | ✅ |
| `idp.evty` | keyword | Auth event type: `SENTRY`, `OPENID`, `QUERY` | ✅ | ✅ |
| `idp.ecode` | integer | IDP error code (0 = success) | ✅ | ✅ |
| `idp.einfo` | keyword | Auth detail (e.g. `bearer valid`, `cookie valid`, `session_token`) | — | ✅ |
| `idp.slogid` | keyword | Session log ID | ✅ | ✅ |
| `idp.grps` | text | User groups | ✅ | ✅ |
| `idp.iargs` | text | OIDC scopes | ✅ | ✅ |
| `MDC.ecode` | integer | MDC error code | ✅ | ✅ |
| `req_state` | integer | Request state | ✅ | ✅ |
| `rqt` | float | Request time (seconds) | ✅ | ✅ |
| `rscd` | integer | Response status code | — | ✅ |
| `ureq` | keyword | Raw HTTP request line | — | ✅ |
| `cip` | ip | Client IP address | — | ✅ |
| `uip` | ip | User/upstream IP address | — | ✅ |
| `srvty` | keyword | Server type | ✅ | ✅ |
| `fields.dpop_name` | keyword | DPOP cluster node name (e.g. `DPOP-PROD-EAST-1`) | — | ✅ |
| `fields.dpop_region` | keyword | DPOP region (e.g. `ALPHA-EAST-1`, `PROD-EAST-1`) | ✅ | ✅ |
| `fields.beat_ip_address` | ip | Filebeat node IP | ✅ | ✅ |
| `geoip.city_name` | keyword | Client geo city (e.g. `Bengaluru`) | — | ✅ |
| `geoip.country_name` | keyword | Client geo country (e.g. `India`) | — | ✅ |
| `eaaclient.*` | object | EAA client metadata fields | — | ✅ |
| `tags` | keyword[] | e.g. `['access-logs', 'linode-dpop']` | ✅ | ✅ |

**Sample query — errors for a tenant in last hour (stage/alpha via MCP)**:
```json
{
  "index": "access-logs-*",
  "query": {
    "bool": {
      "filter": [
        { "term": { "tnid": "TENANT_ID" } },
        { "range": { "idp.ecode": { "gt": 0 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Sample query — access events for a user in last hour (prod via curl)**:

Use `prod_search()` from SKILL.md, with body:
```json
{
  "index": "access-logs-*",
  "body": {
    "query": {
      "bool": {
        "filter": [
          { "term": { "idp.uid": "USERNAME" } },
          { "range": { "@timestamp": { "gte": "now-1h" } } }
        ]
      }
    },
    "sort": [{ "@timestamp": "desc" }],
    "size": 20
  }
}
```

**Prod `hits.total` note**: Returns a plain integer, not `{"value": N}`. Example: `"hits": {"total": 2510, ...}`.

---

## error-logs-*

**Content**: Nginx and application error log lines from DPOP pods.

**Key fields** (from live sample):

| Field | Type | Description |
|---|---|---|
| `@timestamp` | date | Log ingestion timestamp |
| `event_time` | date | Original event time |
| `message` | text | Raw error line (Nginx format: `[error] ...`) |
| `fields.dpop_name` | keyword | DPOP cluster name (e.g. `DPOP-ALPHA-WEST-2`) |
| `fields.dpop_region` | keyword | DPOP region name |
| `fields.beat_ip_address` | ip | Filebeat node IP |
| `log.file.path` | keyword | Source log file path (contains pod name) |
| `log.offset` | long | Byte offset in log file |
| `tags` | keyword[] | e.g. `['error-logs', 'beats_input_codec_plain_applied']` |
| `agent.name` | keyword | Filebeat agent node name |
| `aws.tags.eks:cluster-name` | text | EKS cluster name tag (if applicable) |

**Note**: No `kubernetes.*` fields — pod name is embedded in `log.file.path`.

**Sample query — Redis TILT errors**:
```json
{
  "index": "error-logs-*",
  "query": {
    "bool": {
      "must": [{ "match": { "message": "TILT" } }],
      "filter": [{ "range": { "@timestamp": { "gte": "now-2h" } } }]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 20
}
```

---

## mpop-eks-logs-* / mpop-lke-logs-*

**Content**: Pod stdout/stderr from MPOP EKS and LKE Kubernetes clusters.

**Key fields** (from live sample):

| Field | Type | Description |
|---|---|---|
| `@timestamp` | date | Log ingestion timestamp |
| `message` | text | Log line content |
| `kubernetes.namespace` | keyword | K8s namespace (equals service name, e.g. `agentserver`) |
| `kubernetes.pod.name` | keyword | Full pod name with hash |
| `kubernetes.pod.ip` | ip | Pod IP |
| `kubernetes.pod.uid` | keyword | Pod UUID |
| `kubernetes.container.name` | keyword | Container name |
| `kubernetes.deployment.name` | keyword | Deployment name |
| `kubernetes.replicaset.name` | keyword | ReplicaSet name |
| `kubernetes.node.name` | keyword | Node hostname |
| `kubernetes.node.labels.topology_linode_com/region` | keyword | Linode region |
| `kubernetes.labels.app_kubernetes_io/name` | keyword | App label |
| `kubernetes.labels.app_kubernetes_io/version` | keyword | App version label |
| `container.image.name` | keyword | Full image reference |
| `container.id` | keyword | Container ID |
| `stream` | keyword | `stdout` or `stderr` |
| `dissect.namespace` | keyword | Parsed namespace (duplicate of `kubernetes.namespace`) |
| `dissect.pod_name` | keyword | Parsed pod name |
| `dissect.container_name` | keyword | Parsed container name |
| `host.name` | keyword | K8s node hostname |

**Sample query — errors from a specific namespace**:
```json
{
  "index": "mpop-eks-logs-*",
  "query": {
    "bool": {
      "filter": [
        { "term": { "kubernetes.namespace": "agentserver" } },
        { "term": { "stream": "stderr" } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Sample query — logs from a specific pod**:
```json
{
  "index": "mpop-eks-logs-*",
  "query": {
    "bool": {
      "filter": [
        { "wildcard": { "kubernetes.pod.name": "agentserver-*" } },
        { "range": { "@timestamp": { "gte": "now-30m" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }]
}
```

---

## mgmt-logs-* / mgmt-events-*

**Content**: Management plane application logs and events.

**Important**: `mgmt-logs-*` indices have **no `@timestamp` mapping**. Use `event_time` for time filtering or omit sorting.

**Key fields**:

| Field | Type | Description |
|---|---|---|
| `event_time` | date | Event timestamp (use this instead of `@timestamp`) |
| `message` | text | Log message |

**Sample query**:
```json
{
  "index": "mgmt-logs-*",
  "query": {
    "bool": {
      "must": [{ "match": { "message": "exception" } }],
      "filter": [{ "range": { "event_time": { "gte": "now-1h" } } }]
    }
  },
  "sort": [{ "event_time": "desc" }],
  "size": 20
}
```

---

## agent_applications_metrics-* / agent_system_metrics-*

**Content**: Connector (agent) application and system metrics.

**Key fields**:

| Field | Type | Description |
|---|---|---|
| `@timestamp` | date | Metric timestamp |
| `agent_id` | keyword | Connector agent UUID |
| `app_id` | keyword | Application ID (application metrics only) |

---

## titan-logs-*

**Content**: Titan (SCIM) service logs.

Same `kubernetes.*` field structure as `mpop-eks-logs-*`.

---

## pe-access-* / pe-report-*

**Content**: Policy engine access decisions and reports.

Filter by `message` content or `@timestamp`.

---

## dpmgmt-* / andor-cluster-* / cpar-access-logs-* / cpar-error-logs-* / firewall-logs-*

Specialized logs. Use `opensearch_get_mapping` to get field details before querying.

---

## Common pitfalls

| Pitfall | Solution |
|---|---|
| Query times out on `access-logs-*` | Always add `@timestamp` range filter (gte now-1h or shorter) |
| 0 hits on `mgmt-logs-*` | Use `event_time` not `@timestamp` for time filtering |
| Can't find tenant | `tnid` is the short code (e.g. `pjld3725`), not UUID or full name |
| No kubernetes fields in error-logs | `error-logs-*` has no `kubernetes.*` — pod is in `log.file.path` |
| Field name has `/` or `.` | Use full dotted path in queries (OpenSearch flattens nested objects) |
| Prod curl returns 302 redirect loop | Missing or wrong `User-Agent` — add `-A "Mozilla/5.0 ..."` (Chrome UA) |
| Prod curl returns `{"statusCode":401}` | Cookies expired — log in at `https://logs.go.akamai-access.com` in Chrome, copy fresh `BubbleAppCookie` + `security_authentication` from DevTools → Application → Cookies |
| Prod `hits.total` is int not object | Prod returns `"total": 2510` not `"total": {"value": 2510}` — adjust parsing accordingly |
| User identity field in prod | Use `idp.uid` (e.g. `"sumeetg"`), not `username` or `user` |
