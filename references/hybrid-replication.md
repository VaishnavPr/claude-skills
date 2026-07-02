# PostgreSQL Hybrid Replication Skills

## Quick Reference

### Replication Types

| Type | Use Case | Schema Sync | Version Match |
|------|----------|-------------|---------------|
| Physical (Streaming) | DR standby | Automatic | Required |
| Logical | DDL migration | Manual | Not required |
| Hybrid | Zero-downtime upgrades | Combined | Transition |

---

## Steady-State Operations

### Check Physical Replication Status

```sql
-- On primary: View connected standbys
SELECT
    client_addr,
    state,
    sync_state,
    pg_wal_lsn_diff(sent_lsn, replay_lsn) AS lag_bytes,
    replay_lag
FROM pg_stat_replication;
```

### Check Physical Standby Status

```sql
-- On standby: View replication receiver
SELECT
    status,
    receive_start_lsn,
    received_lsn,
    last_msg_send_time,
    last_msg_receipt_time
FROM pg_stat_wal_receiver;
```

### Monitor Replication Lag

```sql
-- Lag in bytes
SELECT
    client_addr,
    pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS lag_bytes,
    pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)) AS lag_pretty
FROM pg_stat_replication;

-- Lag in time (approximate)
SELECT
    client_addr,
    replay_lag,
    write_lag,
    flush_lag
FROM pg_stat_replication;
```

---

## DDL Migration Setup

### Step 1: Create Publication (Primary)

```sql
-- All tables
CREATE PUBLICATION ddl_pub FOR ALL TABLES;

-- Specific tables
CREATE PUBLICATION ddl_pub FOR TABLE
    users, orders, products;

-- With options
CREATE PUBLICATION ddl_pub FOR ALL TABLES
    WITH (publish = 'insert, update, delete, truncate');
```

### Step 2: Create Subscription (Target)

```sql
CREATE SUBSCRIPTION ddl_sub
    CONNECTION 'host=primary.example.com port=5432 dbname=app user=repl password=secret sslmode=require'
    PUBLICATION ddl_pub
    WITH (
        copy_data = true,
        create_slot = true,
        enabled = true,
        streaming = on,
        synchronous_commit = off
    );
```

### Step 3: Monitor Sync Progress

```sql
-- Check subscription state
SELECT
    subname,
    subenabled,
    subconninfo,
    subslotname
FROM pg_subscription;

-- Check sync status
SELECT
    srsubid,
    srrelid::regclass AS table_name,
    CASE srsync
        WHEN 'i' THEN 'init'
        WHEN 'd' THEN 'data_copy'
        WHEN 's' THEN 'synced'
        WHEN 'r' THEN 'ready'
    END AS sync_state
FROM pg_subscription_rel;

-- Detailed stats
SELECT * FROM pg_stat_subscription;
```

---

## Schema Migration

### Safe DDL Operations (Pre-Cutover)

```sql
-- Add nullable column
ALTER TABLE users ADD COLUMN email_verified boolean;

-- Add column with default
ALTER TABLE users ADD COLUMN status varchar(20) DEFAULT 'active';

-- Create index concurrently (no lock)
CREATE INDEX CONCURRENTLY idx_users_email ON users(email);

-- Add constraint as NOT VALID
ALTER TABLE orders
    ADD CONSTRAINT fk_user_id
    FOREIGN KEY (user_id) REFERENCES users(id)
    NOT VALID;

-- Create new table
CREATE TABLE user_preferences (
    user_id int PRIMARY KEY REFERENCES users(id),
    preferences jsonb DEFAULT '{}'
);
```

### Post-Cutover DDL Operations

```sql
-- Validate constraint
ALTER TABLE orders VALIDATE CONSTRAINT fk_user_id;

-- Alter column type
ALTER TABLE users ALTER COLUMN status TYPE varchar(50);

-- Drop column
ALTER TABLE users DROP COLUMN legacy_field;

-- Drop table
DROP TABLE deprecated_table;
```

---

## Sequence Synchronization

### Sync Single Sequence

```sql
-- Get current value from source
SELECT last_value FROM users_id_seq;

-- Set on target (run on target DB)
SELECT setval('users_id_seq', 12345, true);
```

### Sync All Sequences

```sql
-- Generate sync commands
SELECT format(
    'SELECT setval(%L, %s, true);',
    schemaname || '.' || sequencename,
    last_value
)
FROM pg_sequences
WHERE schemaname = 'public'
AND last_value IS NOT NULL;

-- Using dblink to sync from source
DO $$
DECLARE
    seq_rec RECORD;
    source_val BIGINT;
BEGIN
    FOR seq_rec IN
        SELECT schemaname, sequencename
        FROM pg_sequences
        WHERE schemaname = 'public'
    LOOP
        SELECT last_value INTO source_val
        FROM dblink(
            'host=source dbname=app user=repl',
            format('SELECT last_value FROM %I.%I',
                   seq_rec.schemaname, seq_rec.sequencename)
        ) AS t(last_value bigint);

        IF source_val IS NOT NULL THEN
            PERFORM setval(
                seq_rec.schemaname || '.' || seq_rec.sequencename,
                source_val,
                true
            );
            RAISE NOTICE 'Synced % to %', seq_rec.sequencename, source_val;
        END IF;
    END LOOP;
END $$;
```

---

## Cutover Procedure

### Pre-Cutover Checklist

```sql
-- 1. Check replication lag is zero
SELECT
    CASE
        WHEN lag_bytes = 0 THEN '✓ READY'
        ELSE '✗ LAG: ' || pg_size_pretty(lag_bytes)
    END AS status
FROM (
    SELECT pg_wal_lsn_diff(
        pg_current_wal_lsn(),
        (SELECT received_lsn FROM pg_stat_subscription WHERE subname = 'ddl_sub')
    ) AS lag_bytes
) t;

-- 2. Check no active transactions
SELECT count(*) AS active_transactions
FROM pg_stat_activity
WHERE state = 'active'
AND query NOT LIKE '%pg_stat%';

-- 3. Check tables are in sync
SELECT srrelid::regclass, srsync
FROM pg_subscription_rel
WHERE srsync != 'r';
```

### Execute Cutover

```sql
-- On Source (P1): Set read-only
ALTER SYSTEM SET default_transaction_read_only = on;
SELECT pg_reload_conf();

-- Verify no writes possible
-- (Test: INSERT should fail)

-- On Target (LS1): Wait for final sync
DO $$
BEGIN
    WHILE EXISTS (
        SELECT 1 FROM pg_stat_subscription
        WHERE subname = 'ddl_sub'
        AND received_lsn < latest_end_lsn
    ) LOOP
        PERFORM pg_sleep(1);
    END LOOP;
END $$;

-- On Target: Stop subscription
ALTER SUBSCRIPTION ddl_sub DISABLE;
DROP SUBSCRIPTION ddl_sub;

-- On Target: Sync sequences
-- (Run sequence sync script)

-- Point application to new primary
-- Update DNS/connection strings
```

### Setup Backfeed (Rollback Safety)

```sql
-- On New Primary (LS1)
CREATE PUBLICATION backfeed_pub FOR ALL TABLES;

-- On Old Primary (P1): Enable writes and subscribe
ALTER SYSTEM SET default_transaction_read_only = off;
SELECT pg_reload_conf();

CREATE SUBSCRIPTION backfeed_sub
    CONNECTION 'host=ls1.example.com dbname=app user=repl password=secret'
    PUBLICATION backfeed_pub
    WITH (copy_data = false, create_slot = true, enabled = true);
```

---

## Cleanup Operations

### Remove Logical Replication

```sql
-- On subscriber: Drop subscription
DROP SUBSCRIPTION ddl_sub;

-- On publisher: Drop publication
DROP PUBLICATION ddl_pub;

-- Clean up orphaned slots
SELECT pg_drop_replication_slot('ddl_sub');
```

### Check for Orphaned Slots

```sql
-- Find inactive slots
SELECT
    slot_name,
    slot_type,
    active,
    pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal,
    age(now(), pg_last_wal_receive_lsn()) AS slot_age
FROM pg_replication_slots
WHERE NOT active;

-- Drop orphaned slot (DANGEROUS - verify first)
SELECT pg_drop_replication_slot('orphaned_slot_name');
```

---

## Troubleshooting

### Subscription Errors

```sql
-- Check subscription status
SELECT
    subname,
    subenabled,
    subconninfo
FROM pg_subscription;

-- Check for errors in logs
-- tail -f /var/log/postgresql/postgresql-*.log

-- Refresh publication (if tables added)
ALTER SUBSCRIPTION ddl_sub REFRESH PUBLICATION;

-- Reset subscription (if stuck)
ALTER SUBSCRIPTION ddl_sub DISABLE;
ALTER SUBSCRIPTION ddl_sub ENABLE;
```

### Missing Replica Identity

```sql
-- Find tables without replica identity
SELECT
    c.relname AS table_name,
    CASE c.relreplident
        WHEN 'd' THEN 'default (pk)'
        WHEN 'n' THEN 'nothing'
        WHEN 'f' THEN 'full'
        WHEN 'i' THEN 'index'
    END AS replica_identity
FROM pg_class c
JOIN pg_namespace n ON c.relnamespace = n.oid
WHERE c.relkind = 'r'
AND n.nspname = 'public'
AND c.relreplident = 'n';

-- Fix: Add primary key or set full identity
ALTER TABLE problematic_table REPLICA IDENTITY FULL;
```

### WAL Retention Issues

```sql
-- Check WAL size per slot
SELECT
    slot_name,
    pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal,
    active
FROM pg_replication_slots
ORDER BY pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn) DESC;

-- If slot is abandoned and consuming too much WAL
-- CAUTION: This drops the slot permanently
SELECT pg_drop_replication_slot('abandoned_slot');
```

---

## Monitoring Queries

### Replication Dashboard Query

```sql
SELECT
    'Physical' AS type,
    client_addr::text AS endpoint,
    state,
    pg_size_pretty(pg_wal_lsn_diff(sent_lsn, replay_lsn)) AS lag,
    sync_state AS status
FROM pg_stat_replication

UNION ALL

SELECT
    'Logical' AS type,
    subconninfo AS endpoint,
    CASE WHEN pid IS NOT NULL THEN 'streaming' ELSE 'disconnected' END AS state,
    pg_size_pretty(pg_wal_lsn_diff(latest_end_lsn, received_lsn)) AS lag,
    CASE WHEN subenabled THEN 'enabled' ELSE 'disabled' END AS status
FROM pg_stat_subscription s
JOIN pg_subscription sub ON s.subid = sub.oid;
```

### Alert Conditions

```sql
-- Physical replication lag > 30 minutes (approximate)
SELECT count(*) > 0 AS alert_physical_lag
FROM pg_stat_replication
WHERE replay_lag > interval '30 minutes';

-- Logical replication lag > 5 minutes
SELECT count(*) > 0 AS alert_logical_lag
FROM pg_stat_subscription
WHERE latest_end_time < now() - interval '5 minutes';

-- Slot WAL retention > 10GB
SELECT count(*) > 0 AS alert_wal_retention
FROM pg_replication_slots
WHERE pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn) > 10737418240;
```

---

## Quick Commands

```bash
# Check replication on primary
psql -c "SELECT client_addr, state, sync_state, replay_lag FROM pg_stat_replication;"

# Check subscription on replica
psql -c "SELECT subname, received_lsn, latest_end_lsn FROM pg_stat_subscription;"

# Check slot retention
psql -c "SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) FROM pg_replication_slots;"

# Force checkpoint before cutover
psql -c "CHECKPOINT;"

# Verify read-only mode
psql -c "SHOW default_transaction_read_only;"
```
