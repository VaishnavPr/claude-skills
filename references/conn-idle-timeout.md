# Idle Connection and Statement Timeouts

**Impact: HIGH** -- Timeouts prevent connection leaks, runaway queries, and lock contention

---

## 1. idle_in_transaction_session_timeout

Kills connections that sit idle inside an open transaction. These hold locks and prevent VACUUM.

```sql
-- Set globally (recommended: 30s to 5min depending on workload)
ALTER SYSTEM SET idle_in_transaction_session_timeout = '60s';
SELECT pg_reload_conf();

-- Set per role
ALTER ROLE api_service SET idle_in_transaction_session_timeout = '30s';

-- Set per session
SET idle_in_transaction_session_timeout = '10s';

-- Find idle-in-transaction connections
SELECT pid, usename, state, now() - state_change AS idle_duration, query
FROM pg_stat_activity
WHERE state = 'idle in transaction'
ORDER BY idle_duration DESC;
```

## 2. statement_timeout

Kills queries that run longer than the specified duration.

```sql
-- Set globally (catch runaway queries)
ALTER SYSTEM SET statement_timeout = '30s';
SELECT pg_reload_conf();

-- Set per role (different limits for different services)
ALTER ROLE api_service SET statement_timeout = '10s';
ALTER ROLE analytics_service SET statement_timeout = '300s';  -- Reports need longer

-- Set per session or transaction
SET LOCAL statement_timeout = '5s';  -- Only for this transaction
```

## 3. lock_timeout

Prevents queries from waiting indefinitely for locks.

```sql
-- Set globally
ALTER SYSTEM SET lock_timeout = '5s';
SELECT pg_reload_conf();

-- Common pattern for migrations: fail fast if lock not available
SET lock_timeout = '3s';
ALTER TABLE orders ADD COLUMN new_col TEXT;
-- If table is locked by another transaction, fails after 3s instead of waiting forever
```

## 4. Recommended Settings

```sql
-- Production API server
ALTER ROLE api_service SET statement_timeout = '15s';
ALTER ROLE api_service SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE api_service SET lock_timeout = '5s';

-- Background workers / analytics
ALTER ROLE analytics_service SET statement_timeout = '600s';
ALTER ROLE analytics_service SET idle_in_transaction_session_timeout = '120s';
ALTER ROLE analytics_service SET lock_timeout = '30s';
```

## References
- [PostgreSQL Client Connection Defaults](https://www.postgresql.org/docs/current/runtime-config-client.html)
- [Statement Timeout](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-STATEMENT-TIMEOUT)
