# PostgreSQL Connection Pooling

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 3)

---

## 1. Connection Pool Architecture

### 1.1 Current Pattern (Application-Side)

```python
from psycopg import Connection
from psycopg_pool import ConnectionPool

# Create pool at application startup
connection_pool = ConnectionPool(
    min_size=1,
    max_size=pool_size,  # Default: 5
    timeout=30,
    open=True,
    check=ConnectionPool.check_connection,
    kwargs={
        "dbname": dbname,
        "host": host,
        "password": password,
        "port": port,
        "user": user,
        "row_factory": dict_row,
    },
)

# Usage
with connection_pool.connection() as conn:
    with conn.cursor() as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()
```

### 1.2 Recommended: PgBouncer (Server-Side)

```yaml
# postgres-overlay-values.yaml
postgres:
  cluster:
    enableConnectionPooler: true
    connectionPooler:
      numberOfInstances: 2
      mode: "transaction"
      schema: "pooler"
      user: "pooler"
      maxDBConnections: 100
      resources:
        requests:
          cpu: 200m
          memory: 100Mi
        limits:
          cpu: 500m
          memory: 200Mi
    enableReplicaConnectionPooler: true
```

---

## 2. Pool Sizing

### 2.1 Formula

```python
def calculate_pool_size(
    app_replicas: int,
    expected_concurrent_requests: int,
    pgbouncer_pool_size: int
) -> int:
    """Calculate optimal pool size per application pod."""
    per_pod = expected_concurrent_requests / app_replicas
    recommended = min(per_pod, pgbouncer_pool_size)
    return max(2, int(recommended))

# Example: 3 replicas, 30 concurrent ops, PgBouncer pool=25
pool_size = calculate_pool_size(3, 30, 25)  # Result: 10
```

### 2.2 Configuration

```python
class PostgresConnectionParameters(BaseSettings):
    connection_pool_size: int = Field(
        default=10,
        description="Pool size per pod. Formula: min(concurrent_ops/replicas, pgbouncer_pool)"
    )
    connection_timeout: int = Field(
        default=30,
        description="Timeout in seconds for acquiring connection"
    )
```

---

## 3. Connection Strings

### Master (Writes)

```
# Without PgBouncer
postgresql://user:pass@postgresql-cluster-master.postgres-operator.svc:5432/dbname

# With PgBouncer
postgresql://user:pass@postgresql-cluster-pooler.postgres-operator.svc:5432/dbname
```

### Replica (Reads)

```
# Without PgBouncer
postgresql://user:pass@postgresql-cluster-replica.postgres-operator.svc:5432/dbname

# With PgBouncer (read replica pool)
postgresql://user:pass@postgresql-cluster-pooler-repl.postgres-operator.svc:5432/dbname
```

---

## 4. Read Replica Routing

```python
from enum import Enum

class PostgresEndpoint(Enum):
    MASTER = "master"
    REPLICA = "replica"

def create_connection_pool(endpoint: PostgresEndpoint) -> ConnectionPool:
    """Create pool for master or replica."""
    host = config.host
    if endpoint == PostgresEndpoint.REPLICA:
        host = host.replace("-pooler", "-pooler-repl")

    return ConnectionPool(
        min_size=1,
        max_size=config.pool_size,
        kwargs={
            "host": host,
            "options": "-c default_transaction_read_only=on" if endpoint == PostgresEndpoint.REPLICA else "",
            # ... other params
        }
    )

# Usage
master_pool = create_connection_pool(PostgresEndpoint.MASTER)
replica_pool = create_connection_pool(PostgresEndpoint.REPLICA)

# Writes to master
with master_pool.connection() as conn:
    cursor.execute("INSERT INTO ...")

# Reads from replica
with replica_pool.connection() as conn:
    cursor.execute("SELECT ...")
```

---

## 5. Monitoring

### Key Metrics (PgBouncer)

```sql
-- Check pool status
SHOW POOLS;

-- Key columns:
-- cl_active: Active client connections
-- cl_waiting: Clients waiting for server connection
-- sv_idle: Idle server connections
```

### Alert Conditions

| Condition | Alert | Action |
|-----------|-------|--------|
| `cl_waiting > 0 AND sv_idle = 0` | Pool exhausted | Increase pool size |
| `cl_active / max_pool > 0.8` | Near capacity | Scale horizontally |
| Connection errors | Pool misconfigured | Check credentials |

---

## 6. Best Practices

### DO:
- Use transaction pooling mode for web apps
- Match app pool size to PgBouncer pool
- Use replica pool for read-heavy workloads
- Monitor `cl_waiting` metric

### DON'T:
- Set app pool > PgBouncer pool
- Use session pooling with prepared statements
- Ignore idle connection timeouts
- Share pools across different users

---

## 7. References

- [PgBouncer Configuration](https://www.pgbouncer.org/config.html)
- [Zalando Postgres Operator](https://github.com/zalando/postgres-operator)
- Base Platform: `etp-argocd-apps/postgres-app/`
