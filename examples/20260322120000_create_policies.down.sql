-- PostgreSQL DOWN migration: drop policies table
-- Drop in reverse dependency order

BEGIN;

DROP TRIGGER IF EXISTS update_policies_updated_at ON policies;
DROP POLICY IF EXISTS tenant_isolation ON policies;
ALTER TABLE policies DISABLE ROW LEVEL SECURITY;
DROP TABLE IF EXISTS policies;

COMMIT;
