# RLS Performance Optimization

**Impact: CRITICAL** -- Optimizing RLS policy functions can improve query performance 5-10x

---

## 1. The Problem: Inline Function Calls

RLS policies execute per-row. If the policy calls a function, PostgreSQL may re-evaluate it for every row.

Incorrect:
```sql
-- auth.uid() called for EVERY row in the scan
-- Supabase-specific; generic PostgreSQL: current_setting('app.current_user_id')::uuid
CREATE POLICY user_access ON documents
    FOR SELECT
    USING (user_id = auth.uid());  -- Supabase-specific; generic PostgreSQL: current_setting('app.current_user_id')::uuid
```

## 2. Fix: Wrap in a Subquery (SELECT)

Wrapping the function call in `(SELECT ...)` forces PostgreSQL to evaluate it once and cache the result.

Correct:
```sql
-- auth.uid() evaluated ONCE, result cached for all rows
CREATE POLICY user_access ON documents
    FOR SELECT
    USING (user_id = (SELECT auth.uid()));  -- Supabase-specific; generic PostgreSQL: (SELECT current_setting('app.current_user_id')::uuid)
```

This is the single most impactful RLS performance optimization. It applies to any function call in a USING or WITH CHECK clause.

## 3. SECURITY DEFINER Functions for Complex Policies

For policies that need joins or subqueries, use a SECURITY DEFINER function with careful access control.

Incorrect:
```sql
-- Subquery in policy re-executes for each row
CREATE POLICY team_access ON documents
    FOR SELECT
    USING (
        team_id IN (
            SELECT team_id FROM team_members
            WHERE user_id = current_setting('app.current_user_id')::uuid
        )
    );
```

Correct:
```sql
-- Cached function: evaluates once, returns set of team IDs
CREATE OR REPLACE FUNCTION get_user_team_ids()
RETURNS SETOF uuid
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT team_id FROM team_members
    WHERE user_id = current_setting('app.current_user_id')::uuid;
$$;

-- Policy uses cached function result
CREATE POLICY team_access ON documents
    FOR SELECT
    USING (team_id IN (SELECT get_user_team_ids()));
```

## 4. Index Alignment

Ensure your RLS policy columns have indexes that match your query patterns.

```sql
-- If your policy uses tenant_id:
CREATE POLICY tenant_isolation ON orders
    FOR ALL
    USING (tenant_id = (SELECT current_setting('app.current_tenant_id')::uuid));

-- Ensure there's an index for the combined filter
CREATE INDEX idx_orders_tenant ON orders(tenant_id);

-- For queries that also filter on status:
CREATE INDEX idx_orders_tenant_status ON orders(tenant_id, status);
```

## 5. Measuring RLS Overhead

```sql
-- Compare query time with and without RLS
SET app.current_tenant_id = 'test-tenant';

-- With RLS
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE status = 'pending';

-- Without RLS (as superuser)
SET ROLE postgres;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE status = 'pending';
RESET ROLE;
```

## References
- [PostgreSQL RLS Performance](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [SECURITY DEFINER Functions](https://www.postgresql.org/docs/current/sql-createfunction.html)
