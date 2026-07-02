# Connection Limits and max_connections Tuning

**Impact: CRITICAL** -- Exceeding connection limits causes outages; over-provisioning wastes memory

---

## 1. Understanding max_connections

```sql
-- Check current setting
SHOW max_connections;  -- Default: 100

-- Each connection uses approximately:
-- ~5-10 MB RAM (work_mem + temp_buffers + overhead)
-- Formula: max_connections × per_connection_memory < available_ram - shared_buffers
```

## 2. Right-Sizing max_connections

```sql
-- Check current connection usage
SELECT count(*) AS current_connections,
       (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') AS max,
       round(100.0 * count(*) / (SELECT setting::int FROM pg_settings WHERE name = 'max_connections'), 1) AS pct_used
FROM pg_stat_activity;

-- Connections by state
SELECT state, count(*)
FROM pg_stat_activity
GROUP BY state ORDER BY count DESC;

-- If most connections are 'idle': consider connection pooling
-- If hitting max: add PgBouncer or increase max_connections
```

## 3. Per-Role Connection Limits

```sql
-- Limit connections per role to prevent one service from exhausting the pool
ALTER ROLE api_service CONNECTION LIMIT 50;
ALTER ROLE analytics_service CONNECTION LIMIT 10;
ALTER ROLE admin_user CONNECTION LIMIT 5;

-- Check role limits
SELECT rolname, rolconnlimit
FROM pg_roles
WHERE rolconnlimit > 0;
```

## 4. Per-Database Connection Limits

```sql
-- Limit connections per database
ALTER DATABASE mydb CONNECTION LIMIT 200;

-- Check database limits
SELECT datname, datconnlimit
FROM pg_database
WHERE datconnlimit > 0;
```

## 5. Reserved Connections

```sql
-- superuser_reserved_connections: kept for superusers when max is reached
-- Default: 3 — keeps admin access available during connection storms
SHOW superuser_reserved_connections;

-- PostgreSQL 16+: reserved_connections for non-superuser emergency access
-- ALTER SYSTEM SET reserved_connections = 5;
```

## 6. Emergency: Too Many Connections

```sql
-- Kill idle connections to free up slots
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE state = 'idle'
  AND state_change < now() - interval '10 minutes'
  AND pid != pg_backend_pid();

-- Find connections by application
SELECT application_name, count(*)
FROM pg_stat_activity
GROUP BY application_name
ORDER BY count DESC;
```

## References
- [PostgreSQL Connection Settings](https://www.postgresql.org/docs/current/runtime-config-connection.html)
- [pg_stat_activity](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-ACTIVITY-VIEW)
