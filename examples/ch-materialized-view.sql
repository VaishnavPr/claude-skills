-- Example: Add a daily DLP aggregation materialized view
-- File: migrations/clickhouse/00004_add_dlp_daily_mv.sql

-- +goose Up
-- +goose StatementBegin
CREATE TABLE IF NOT EXISTS dlp_daily (
    tenant_id       UInt32,
    application     LowCardinality(String),
    policy_name     LowCardinality(String),
    day             Date,
    violation_count AggregateFunction(count)
) ENGINE = AggregatingMergeTree()
PARTITION BY (tenant_id, toYYYYMM(day))
ORDER BY (tenant_id, application, policy_name, day);
-- +goose StatementEnd

-- +goose StatementBegin
CREATE MATERIALIZED VIEW IF NOT EXISTS dlp_daily_mv
TO dlp_daily
AS SELECT
    tenant_id,
    application,
    policy_name,
    toDate(event_time) AS day,
    countState() AS violation_count
FROM dlp_events
GROUP BY tenant_id, application, policy_name, day;
-- +goose StatementEnd

-- +goose Down
DROP VIEW IF EXISTS dlp_daily_mv;
DROP TABLE IF EXISTS dlp_daily;

-- Query example:
-- SELECT
--     application,
--     policy_name,
--     day,
--     countMerge(violation_count) AS total_violations
-- FROM dlp_daily
-- WHERE tenant_id = 10000
-- GROUP BY application, policy_name, day
-- ORDER BY day;
