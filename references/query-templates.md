# EAA OpenSearch Query Templates

Pre-built queries for the most common EAA debugging scenarios, built from confirmed
`access-logs-*` field data observed in live production logs.

---

## How to use

### MCP clusters (alpha, admin)

Pass the query body directly to the `search` MCP tool:

```
use opensearch-alpha search tool
index: access-logs-*
query: <QUERY_BODY from template below>
size: 50
sort: [{"@timestamp": "desc"}]
```

### Curl clusters (portal, prod, prod-t3)

Wrap the query in the OSD proxy format and pass to the appropriate search function
from SKILL.md (`portal_search()`, `prod_search()`, `prod_t3_search()`):

```python
portal_search('access-logs-*', <QUERY_BODY from template below>)
prod_search('access-logs-*', <QUERY_BODY from template below>)
```

### Field availability by cluster

| Field | alpha/admin (stage) | portal (SQA) | prod / prod-t3 |
|---|---|---|---|
| `@timestamp` | ✅ | ✅ | ✅ |
| `idp.ecode` | ✅ | ✅ | ✅ |
| `idp.evty` | ✅ | ✅ | ✅ |
| `idp.uid` | ✅ | ✅ | ✅ |
| `tnid` | ✅ | ✅ | ✅ |
| `app` | ✅ | ✅ | ✅ |
| `rqt` | ✅ | ✅ | ✅ |
| `rscd` (HTTP status code) | — | ✅ | ✅ |
| `geoip.*` | — | — | ✅ |
| `cip` (client IP) | — | — | ✅ |
| `fields.dpop_name` | — | — | ✅ |

> **Note**: `rscd`-based templates only apply to portal, prod, and prod-t3.
> Templates marked **All clusters** work on alpha/admin/portal/prod/prod-t3.

---

## Template 1 — IDP Auth Failures

**Scenario**: User reports login failure; verify authentication errors are occurring.  
**Clusters**: All clusters  
**Key fields**: `idp.ecode` (>0 = error), `idp.einfo`, `idp.uid`, `app`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "idp.ecode": { "gt": 0 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Narrow to a specific user:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "idp.uid": "USERNAME" } },
        { "range": { "idp.ecode": { "gt": 0 } } },
        { "range": { "@timestamp": { "gte": "now-2h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Narrow to a specific app:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "app": "myapp.login.go.akamai-access.com" } },
        { "range": { "idp.ecode": { "gt": 0 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Fields to examine in results**: `idp.ecode`, `idp.einfo`, `idp.evty`, `idp.uid`, `app`, `tnid`

---

## Template 2 — User Access Trace

**Scenario**: Trace all activity for a specific user (auth events, apps accessed, response codes).  
**Clusters**: All clusters  
**Key fields**: `idp.uid`, `idp.evty` (SENTRY/OPENID/QUERY), `app`, `rscd`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "idp.uid": "USERNAME" } },
        { "range": { "@timestamp": { "gte": "now-6h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 100
}
```

**Pro tip (prod only)**: also check `rscd` in results to see HTTP response codes per event.
From live prod data: `idp.evty` values seen are `SENTRY`, `OPENID`, `QUERY` — each represents
a different phase of the auth/access pipeline.

---

## Template 3 — Auth Event Breakdown by Type

**Scenario**: Understand the distribution of auth event types for a tenant or user.  
**Clusters**: All clusters  
**Key fields**: `idp.evty` (aggregated)

```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "tnid": "TENANT_ID" } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "aggs": {
    "by_event_type": {
      "terms": { "field": "idp.evty", "size": 10 }
    },
    "by_ecode": {
      "terms": { "field": "idp.ecode", "size": 10 }
    }
  },
  "size": 0
}
```

**Expected output**: buckets like `{"key": "SENTRY", "doc_count": 800}`, `{"key": "OPENID", "doc_count": 200}`.

---

## Template 4 — Slow Requests

**Scenario**: Identify requests exceeding a latency threshold (rqt = request time in seconds).  
**Clusters**: All clusters  
**Key fields**: `rqt` (float, seconds), `app`, `idp.uid`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "rqt": { "gt": 5.0 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "rqt": "desc" }],
  "size": 50
}
```

**Narrow to an app and lower the threshold for P95 investigation:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "app": "myapp.login.go.akamai-access.com" } },
        { "range": { "rqt": { "gt": 2.0 } } },
        { "range": { "@timestamp": { "gte": "now-30m" } } }
      ]
    }
  },
  "sort": [{ "rqt": "desc" }],
  "size": 50
}
```

---

## Template 5 — 5xx Backend Errors

**Scenario**: Backend service errors (Nginx upstream failure, app crash, gateway timeout).  
**Clusters**: portal, prod, prod-t3 only (`rscd` not present on stage alpha/admin)  
**Key fields**: `rscd` (500–599), `app`, `fields.dpop_name`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "rscd": { "gte": 500 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Narrow to a specific app:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "app": "myapp.login.go.akamai-access.com" } },
        { "range": { "rscd": { "gte": 500 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**From live prod data**: `rscd=500` events were observed — examine `fields.dpop_name` to identify
which DPOP node is producing the errors.

---

## Template 6 — 4xx Auth and Access Failures

**Scenario**: HTTP-layer auth rejections. `rscd=401` = unauthenticated; `rscd=403` = policy denied.  
**Clusters**: portal, prod, prod-t3 only  
**Key fields**: `rscd`, `idp.ecode`, `idp.uid`, `app`

**401 Unauthorized (session expired / token invalid):**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "rscd": 401 } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**403 Forbidden (policy engine denial):**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "rscd": 403 } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Combined 4xx for a specific user — auth + access denied in one query:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "idp.uid": "USERNAME" } },
        { "range": { "rscd": { "gte": 400, "lt": 500 } } },
        { "range": { "@timestamp": { "gte": "now-6h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

---

## Template 7 — 302 Redirect Loops

**Scenario**: User stuck in redirect loop — browser loops on BubbleIdP or SAML auth redirects.
Signature: repeated `rscd=302` with `idp.ecode > 0`.  
**Clusters**: portal, prod, prod-t3 only  
**Key fields**: `rscd=302`, `idp.ecode`, `idp.uid`, `cip`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "rscd": 302 } },
        { "range": { "idp.ecode": { "gt": 0 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Narrow to a user reporting a loop:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "idp.uid": "USERNAME" } },
        { "term": { "rscd": 302 } },
        { "range": { "@timestamp": { "gte": "now-2h" } } }
      ]
    }
  },
  "sort": [{ "@timestamp": "desc" }],
  "size": 50
}
```

**Pro tip**: a loop pattern shows many consecutive 302s from the same `cip` (client IP) or `idp.uid`
within seconds — check the `@timestamp` spacing in results.

---

## Template 8 — Error Rate Summary by Status Code

**Scenario**: Get a count breakdown of all HTTP response codes to understand overall error rate.  
**Clusters**: portal, prod, prod-t3 only  
**Key fields**: `rscd` (aggregated)

```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "aggs": {
    "by_status_code": {
      "terms": { "field": "rscd", "size": 20, "order": { "_count": "desc" } }
    }
  },
  "size": 0
}
```

**Narrow to a specific app:**
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "app": "myapp.login.go.akamai-access.com" } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "aggs": {
    "by_status_code": {
      "terms": { "field": "rscd", "size": 20, "order": { "_count": "desc" } }
    },
    "error_rate_over_time": {
      "date_histogram": {
        "field": "@timestamp",
        "fixed_interval": "5m"
      },
      "aggs": {
        "errors_5xx": {
          "filter": { "range": { "rscd": { "gte": 500 } } }
        }
      }
    }
  },
  "size": 0
}
```

> **prod note**: `hits.total` returns a plain integer (e.g. `"total": 2510`), not `{"value": 2510}`.
> Adjust parsing if iterating over agg results in Python.

---

## Template 9 — DPOP Node Error Distribution

**Scenario**: Identify which DPOP cluster nodes are generating 5xx errors — useful for
isolating a bad node or region.  
**Clusters**: prod, prod-t3 (field confirmed on prod; `fields.dpop_name` also on stage)  
**Key fields**: `fields.dpop_name`, `rscd`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "rscd": { "gte": 500 } } },
        { "range": { "@timestamp": { "gte": "now-1h" } } }
      ]
    }
  },
  "aggs": {
    "errors_by_dpop_node": {
      "terms": { "field": "fields.dpop_name", "size": 30, "order": { "_count": "desc" } }
    }
  },
  "size": 0
}
```

**From live prod data**: active DPOP nodes include `DPOP-LIN-WAS-DM`, `DPOP-LIN-AOA-IAD-DM`,
`DPOP-USW-CC`, `DPOP-AKW-DM`. A single node with disproportionately high 5xx count
suggests a node-level issue.

---

## Template 10 — Geo Distribution of Access

**Scenario**: See where users are authenticating from — useful for detecting geo-anomalous
access or verifying regional coverage.  
**Clusters**: prod, prod-t3 only (geoip not present on stage)  
**Key fields**: `geoip.city_name`, `geoip.country_name`, `cip`

```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "idp.uid": "USERNAME" } },
        { "range": { "@timestamp": { "gte": "now-24h" } } }
      ]
    }
  },
  "aggs": {
    "by_city": {
      "terms": { "field": "geoip.city_name", "size": 20 }
    },
    "by_country": {
      "terms": { "field": "geoip.country_name", "size": 20 }
    }
  },
  "size": 0
}
```

**From live prod data**: a typical session for an India-based engineer shows ~95% Bengaluru,
~4% Ashburn (VPN exit), ~1% other. Unexpected countries warrant investigation.

---

## Quick reference — template selection guide

| Symptom / Question | Template | Clusters |
|---|---|---|
| User says login is failing | #1 IDP Auth Failures | All |
| Trace all activity for a user | #2 User Access Trace | All |
| Auth event type distribution (SENTRY/OPENID/QUERY) | #3 Auth Event Breakdown | All |
| App is slow / high latency | #4 Slow Requests | All |
| 500/502/503 errors on an app | #5 5xx Backend Errors | portal, prod, prod-t3 |
| 401/403 responses | #6 4xx Failures | portal, prod, prod-t3 |
| User stuck in browser redirect loop | #7 302 Redirect Loops | portal, prod, prod-t3 |
| Overall error rate for an app | #8 Error Rate Summary | portal, prod, prod-t3 |
| Which DPOP node is generating errors | #9 DPOP Node Distribution | prod, prod-t3 |
| Where is a user authenticating from | #10 Geo Distribution | prod, prod-t3 |
