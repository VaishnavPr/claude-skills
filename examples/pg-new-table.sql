-- Example: Add a file_sharing_rules table (tenant-scoped with RLS)
-- Up migration: migrations/postgres/000003_create_file_sharing_rules.up.sql

BEGIN;

CREATE TABLE IF NOT EXISTS file_sharing_rules (
    id          SERIAL PRIMARY KEY,
    tenant_id   INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name        VARCHAR(255) NOT NULL,
    pattern     VARCHAR(255) NOT NULL,
    action      VARCHAR(50) DEFAULT 'block',
    enabled     BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_file_sharing_rules_tenant ON file_sharing_rules(tenant_id);
CREATE INDEX IF NOT EXISTS idx_file_sharing_rules_tenant_enabled
    ON file_sharing_rules(tenant_id, enabled) WHERE enabled = true;

CREATE TRIGGER update_file_sharing_rules_updated_at
    BEFORE UPDATE ON file_sharing_rules
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE file_sharing_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE file_sharing_rules FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON file_sharing_rules
    FOR ALL
    USING (tenant_id = current_tenant_id());

COMMIT;

-- Down migration: migrations/postgres/000003_create_file_sharing_rules.down.sql
--
-- BEGIN;
--
-- DROP TRIGGER IF EXISTS update_file_sharing_rules_updated_at ON file_sharing_rules;
-- DROP POLICY IF EXISTS tenant_isolation ON file_sharing_rules;
-- ALTER TABLE file_sharing_rules DISABLE ROW LEVEL SECURITY;
-- DROP TABLE IF EXISTS file_sharing_rules;
--
-- COMMIT;
