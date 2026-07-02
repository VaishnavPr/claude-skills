-- Example: Add risk_score column to cloud_apps
-- Up migration: migrations/postgres/000003_add_risk_score_to_cloud_apps.up.sql

BEGIN;

ALTER TABLE cloud_apps ADD COLUMN IF NOT EXISTS risk_score INTEGER DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_cloud_apps_risk
    ON cloud_apps(tenant_id, risk_score) WHERE risk_score > 50;

COMMIT;

-- Down migration: migrations/postgres/000003_add_risk_score_to_cloud_apps.down.sql
--
-- BEGIN;
--
-- DROP INDEX IF EXISTS idx_cloud_apps_risk;
-- ALTER TABLE cloud_apps DROP COLUMN IF EXISTS risk_score;
--
-- COMMIT;
