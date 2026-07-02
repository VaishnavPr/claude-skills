# ClickHouse Connection Management

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2)

---

## 1. Python: clickhouse-connect Library

### 1.1 Thread-Safe Pattern (Per-Request Clients)

```python
from clickhouse_connect import get_client
from clickhouse_connect.driver import httputil
from contextlib import contextmanager

# Create shared connection pool (once at startup)
connection_pool = httputil.get_pool_manager(
    maxsize=16,  # max concurrent HTTP connections
    num_pools=1  # single pool for all clients
)

@contextmanager
def get_managed_client():
    """Create client per request, reuse HTTP connections."""
    client = get_client(
        database="ailabeling",
        host="clickhouse-clickhouse.clickhouse.svc.cluster.local",
        password=password.get_secret_value(),
        pool_mgr=connection_pool,  # Reuse HTTP connections
        port=8443,
        secure=True,
        user="ail-backend-piquillo"
    )
    try:
        yield client
    finally:
        try:
            client.close()
        except Exception:
            pass

# Usage: Per-query client creation
def query(sql: str, params: dict):
    with get_managed_client() as client:
        return client.query(sql, params)
```

**Why this pattern:**
- ClickHouse clients are NOT thread-safe for concurrent queries
- HTTP connection pool (pool_mgr) IS thread-safe and efficient
- Each request gets a fresh client, but underlying HTTP connections are reused
- Automatic cleanup via context manager

### 1.2 Configuration Class

```python
from pydantic import BaseSettings, SecretStr, Field

class ClickHouseConnectionParameters(BaseSettings):
    dbname: str = "ailabeling"
    host: str = "clickhouse-clickhouse.clickhouse.svc.cluster.local"
    port: int = 8443  # HTTPS port
    tls: bool = True
    pool_max_connections: int = Field(
        default=16,
        description="HTTP connection pool size"
    )
    user: str = "ail-backend-piquillo"
    password: SecretStr  # From environment variable

    class Config:
        env_prefix = "CLICKHOUSE_"
```

### 1.3 Query Parameterization

```python
# Parameterized queries with type hints
query = """
SELECT *
FROM {table:Identifier}
WHERE
    customer_id = {customer_id:String} AND
    asset_id = {asset_id:UUID} AND
    suggestion_id = {suggestion_id:UUID}
LIMIT {limit:Int}
"""

result = client.query(query, {
    "table": "connections_table",
    "customer_id": "customer123",
    "asset_id": uuid.UUID("..."),
    "suggestion_id": uuid.UUID("..."),
    "limit": 100
})
```

**Type Hints Available:**
- `{param:String}` - String values
- `{param:Int}` / `{param:UInt64}` - Integers
- `{param:UUID}` - UUID values
- `{param:Identifier}` - Table/column names (safe identifier)
- `{param:DateTime}` - Date/time values

---

## 2. Native Protocol (clickhouse-client)

### 2.1 Shell Scripts (Argo Workflows)

```bash
# TCP protocol on port 9000
clickhouse-client \
    -mn \  # multiquery, no pager
    -q "SELECT * FROM system.parts;" \
    --host="clickhouse-clickhouse.clickhouse.svc.cluster.local" \
    --port="9000" \
    --user="$CLICKHOUSE_USER" \
    --password="$CLICKHOUSE_PASSWORD"
```

### 2.2 Distributed DDL Operations

```bash
# Cluster-wide operations with timeout
clickhouse-client \
    --distributed_ddl_task_timeout=360 \
    --receive_timeout=360 \
    --max_execution_time=360 \
    -q "OPTIMIZE TABLE etp_reports.dns_events ON CLUSTER '{cluster}' FINAL;"
```

---

## 3. Protocol Comparison

| Feature | HTTP (8123/8443) | Native (9000/9440) |
|---------|------------------|---------------------|
| Use Case | App connections | Admin ops, bulk loads |
| Load Balancing | Standard HTTP LB | Custom logic required |
| TLS Support | Standard HTTPS | Custom SSL |
| Connection Pool | HTTP/2 multiplexing | TCP connection pool |
| Best For | REST APIs, web apps | CLI tools, Spark jobs |

---

## 4. Connection Strings

### Internal Kubernetes

```
# HTTP (development only)
http://clickhouse-clickhouse.clickhouse.svc.cluster.local:8123

# HTTPS (production)
https://clickhouse-clickhouse.clickhouse.svc.cluster.local:8443

# Native TLS
clickhouse-clickhouse.clickhouse.svc.cluster.local:9440
```

### Environment Variables

```yaml
env:
  - name: CLICKHOUSE_HOST
    value: "clickhouse-clickhouse.clickhouse.svc.cluster.local"
  - name: CLICKHOUSE_PORT
    value: "8443"
  - name: CLICKHOUSE_USER
    valueFrom:
      secretKeyRef:
        name: clickhouse-user-secret
        key: username
  - name: CLICKHOUSE_PASSWORD
    valueFrom:
      secretKeyRef:
        name: clickhouse-user-secret
        key: password
```

---

## 5. Error Handling

### Retry Pattern

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
def query_with_retry(sql: str, params: dict):
    with get_managed_client() as client:
        return client.query(sql, params)
```

### Logging Decorator

```python
import functools
import logging

logger = logging.getLogger(__name__)

def log_clickhouse_errors(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"ClickHouse error in {func.__name__}: {e}")
            raise
    return wrapper
```

---

## 6. Testing

### Docker Compose Setup

```yaml
services:
  clickhouse:
    image: clickhouse/clickhouse-server:latest
    ports:
      - "58123:8123"
    volumes:
      - ./init-scripts:/docker-entrypoint-initdb.d
```

### Pytest Fixtures

```python
import pytest
from clickhouse_connect import get_client

@pytest.fixture(scope="session")
def clickhouse_client():
    client = get_client(
        host="localhost",
        port=58123,
        username="default",
        password=""
    )
    yield client
    client.close()
```

---

## 7. References

- [clickhouse-connect documentation](https://clickhouse.com/docs/en/integrations/python)
- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
- AIP Backend: `aip-ail-backend/piquillo/dependencies/asset_repository.py`
