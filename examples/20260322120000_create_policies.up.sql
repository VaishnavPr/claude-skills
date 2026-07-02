-- PostgreSQL UP migration: create policies table
-- Tool: golang-migrate
-- Usage: migrate -path migrations/postgres -database $PG_URL up

BEGIN;

CREATE TABLE IF NOT EXISTS policies (
    id                  SERIAL PRIMARY KEY,
    tenant_id           UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name                TEXT NOT NULL,
    description         TEXT,
    enabled             BOOLEAN NOT NULL DEFAULT true,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Always index tenant_id
CREATE INDEX IF NOT EXISTS idx_policies_tenant ON policies(tenant_id);

-- Composite index for common query pattern
CREATE INDEX IF NOT EXISTS idx_policies_tenant_enabled
    ON policies(tenant_id, enabled) WHERE enabled = true;

-- Audit trigger (update_updated_at_column is defined in the initial migration)
CREATE TRIGGER update_policies_updated_at
    BEFORE UPDATE ON policies
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security — both ENABLE and FORCE are required
ALTER TABLE policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE policies FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON policies
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant_id')::UUID);

COMMIT;
