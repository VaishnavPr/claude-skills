-- Example: Add a dlp_events table to ClickHouse
-- File: migrations/clickhouse/00003_create_dlp_events.sql

-- +goose Up
-- +goose StatementBegin
CREATE TABLE IF NOT EXISTS dlp_events (
    event_id        UUID DEFAULT generateUUIDv4(),
    tenant_id       UInt32,
    user_email      String,
    policy_name     LowCardinality(String),
    violation       LowCardinality(String),
    application     LowCardinality(String),
    severity        LowCardinality(String),
    details         String,
    event_time      DateTime64(3) DEFAULT now64(3),
    created_at      DateTime64(3) DEFAULT now64(3)
) ENGINE = MergeTree()
PARTITION BY (tenant_id, toYYYYMM(event_time))
ORDER BY (tenant_id, application, policy_name, event_time, event_id)
TTL toDateTime(event_time) + INTERVAL 90 DAY DELETE
SETTINGS index_granularity = 8192;
-- +goose StatementEnd

-- +goose Down
DROP TABLE IF EXISTS dlp_events;
