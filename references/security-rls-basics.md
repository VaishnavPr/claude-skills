# Row-Level Security (RLS) Fundamentals

**Impact: CRITICAL** -- RLS provides database-enforced tenant isolation and access control

---

## 1. Enabling RLS

```sql
-- Enable RLS on a table (no policies = deny all access)
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Force RLS for table owners too (recommended for testing)
ALTER TABLE orders FORCE ROW LEVEL SECURITY;

-- Disable RLS (removes all enforcement)
ALTER TABLE orders DISABLE ROW LEVEL SECURITY;
```

## 2. Permissive Policies (OR logic)

Permissive policies combine with OR — if ANY permissive policy passes, the row is visible.

```sql
-- Users can see their own orders
CREATE POLICY users_own_orders ON orders
    FOR SELECT
    USING (user_id = current_setting('app.current_user_id')::uuid);
    -- Supabase-specific alternative: USING (user_id = auth.uid())

-- Admins can see all orders
CREATE POLICY admins_all_orders ON orders
    FOR SELECT
    USING (current_setting('app.current_role') = 'admin');

-- Result: user sees own orders OR admin sees all (OR logic)
```

## 3. Restrictive Policies (AND logic)

Restrictive policies combine with AND — ALL restrictive policies must pass.

```sql
-- Restrictive: must be in same tenant
CREATE POLICY tenant_isolation ON orders
    AS RESTRICTIVE
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant_id')::uuid);

-- Permissive: can see own orders within tenant
CREATE POLICY own_orders ON orders
    FOR SELECT
    USING (user_id = current_setting('app.current_user_id')::uuid);

-- Result: tenant must match (AND) user must own the order
```

## 4. Per-Operation Policies

```sql
-- SELECT: who can read
CREATE POLICY read_orders ON orders
    FOR SELECT
    USING (tenant_id = current_setting('app.current_tenant_id')::uuid);

-- INSERT: who can create (WITH CHECK validates new rows)
CREATE POLICY insert_orders ON orders
    FOR INSERT
    WITH CHECK (tenant_id = current_setting('app.current_tenant_id')::uuid);

-- UPDATE: who can modify (USING filters visible rows, WITH CHECK validates new values)
CREATE POLICY update_orders ON orders
    FOR UPDATE
    USING (tenant_id = current_setting('app.current_tenant_id')::uuid)
    WITH CHECK (tenant_id = current_setting('app.current_tenant_id')::uuid);

-- DELETE: who can remove
CREATE POLICY delete_orders ON orders
    FOR DELETE
    USING (
        tenant_id = current_setting('app.current_tenant_id')::uuid
        AND current_setting('app.current_role') = 'admin'
    );
```

## 5. Setting Session Context

```sql
-- Set tenant context at the start of each request
SET LOCAL app.current_tenant_id = 'tenant-uuid-here';
SET LOCAL app.current_user_id = 'user-uuid-here';
SET LOCAL app.current_role = 'admin';

-- SET LOCAL is transaction-scoped (automatically cleared at COMMIT/ROLLBACK)
-- Prefer SET LOCAL over SET for security
```

## 6. Viewing Active Policies

```sql
SELECT schemaname, tablename, policyname, permissive, roles, cmd, qual, with_check
FROM pg_policies
WHERE tablename = 'orders';
```

## References
- [PostgreSQL Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [CREATE POLICY](https://www.postgresql.org/docs/current/sql-createpolicy.html)
