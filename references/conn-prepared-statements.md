# Prepared Statements and Connection Pooling

**Impact: MEDIUM** -- Prepared statements improve performance but conflict with transaction-mode pooling

---

## 1. Prepared Statement Basics

```sql
-- Server-side prepared statement
PREPARE get_order (uuid) AS
    SELECT id, status, total FROM orders WHERE id = $1;

EXECUTE get_order('abc-123');

-- Benefits: parse + plan once, execute many times
-- Saves ~20-30% on repeated queries
```

## 2. The Pooling Conflict

```
Transaction-mode pooling (PgBouncer):
- Client gets a different server connection each transaction
- Prepared statements are bound to a specific server connection
- Statement prepared on Connection A doesn't exist on Connection B
- Result: "prepared statement does not exist" errors
```

## 3. Solutions

```python
# Solution 1: Use extended query protocol (most ORMs do this automatically)
# psycopg3 uses the extended protocol by default — no explicit PREPARE needed
import psycopg
with psycopg.connect(conninfo) as conn:
    # This uses the extended protocol (parse/bind/execute per query)
    conn.execute("SELECT * FROM orders WHERE id = %s", [order_id])

# Solution 2: Disable server-side prepared statements in your driver
# psycopg3:
conn = psycopg.connect(conninfo, prepare_threshold=None)  # Disable prepared statements

# SQLAlchemy:
engine = create_engine(url, connect_args={"prepare_threshold": None})
```

```ini
# Solution 3: PgBouncer 1.21+ with prepared statement support
[pgbouncer]
max_prepared_statements = 100    ; Enable prepared statement tracking
pool_mode = transaction
```

## 4. Detecting Prepared Statement Issues

```sql
-- Check for prepared statement errors in PostgreSQL logs
-- Look for: "prepared statement X does not exist"

-- View prepared statements on current connection
SELECT name, statement, prepare_time FROM pg_prepared_statements;
```

## References
- [PostgreSQL PREPARE](https://www.postgresql.org/docs/current/sql-prepare.html)
- [PgBouncer Prepared Statements](https://www.pgbouncer.org/config.html)
