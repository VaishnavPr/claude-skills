# Connection Pooling Operations

**Impact: CRITICAL** -- Proper pool management prevents connection exhaustion and reduces latency

> For pool architecture and sizing, see `database-design/references/connection-pooling.md`

---

## 1. Transaction vs Session Pooling Mode

```
Transaction mode (recommended):
- Connection returned to pool after each transaction
- Supports many more clients than server connections
- ⚠️ Cannot use: prepared statements, SET, LISTEN/NOTIFY, advisory locks

Session mode:
- Connection held for entire client session
- Supports all PostgreSQL features
- Fewer concurrent clients supported
```

```ini
# PgBouncer configuration
[pgbouncer]
pool_mode = transaction          ; transaction | session | statement
max_client_conn = 1000           ; max client connections
default_pool_size = 25           ; server connections per user/database pair
reserve_pool_size = 5            ; extra connections for burst traffic
reserve_pool_timeout = 3         ; seconds before using reserve pool
```

## 2. Pool Health Monitoring

```sql
-- PgBouncer: check pool status
SHOW POOLS;
-- Key columns: cl_active, cl_waiting, sv_active, sv_idle, sv_used

-- PgBouncer: check client connections
SHOW CLIENTS;

-- PgBouncer: check server connections
SHOW SERVERS;

-- Application-level: check connection wait times
-- If cl_waiting > 0 consistently, increase pool size or optimize queries
```

## 3. Pool Draining for Maintenance

```sql
-- PgBouncer: graceful pause (waits for active transactions to finish)
PAUSE mydb;

-- Perform maintenance (e.g., PostgreSQL restart, failover)

-- Resume connections
RESUME mydb;

-- Force disconnect all clients (use with caution)
KILL mydb;
```

## 4. Application-Level Pooling

```python
# psycopg3 pool with health checking
from psycopg_pool import ConnectionPool

pool = ConnectionPool(
    conninfo="host=pgbouncer port=6432 dbname=mydb",
    min_size=5,
    max_size=20,
    max_idle=300,         # Close idle connections after 5 min
    max_lifetime=3600,    # Recycle connections after 1 hour
    check=ConnectionPool.check_connection,  # Built-in health check
    timeout=30,           # Wait max 30s for a connection
)

# Always use context manager to return connection to pool
with pool.connection() as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
```

## 5. Connection Pooling Checklist

- Set `default_pool_size` based on: PostgreSQL `max_connections` / number of pools
- Enable `server_check_query = SELECT 1` for health checks
- Set `server_idle_timeout` to close idle backend connections
- Monitor `cl_waiting` — if consistently > 0, pool is undersized
- Use `transaction` mode unless you need session features

## References
- [PgBouncer Documentation](https://www.pgbouncer.org/config.html)
- [PostgreSQL Connection Management](https://www.postgresql.org/docs/current/runtime-config-connection.html)
