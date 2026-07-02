-- ClickHouse migration: create events table
-- Tool: goose
-- Usage: goose -dir migrations/clickhouse clickhouse "$CH_DSN" up

-- +goose Up
-- +goose StatementBegin
CREATE TABLE IF NOT EXISTS events (
    event_id        UUID DEFAULT generateUUIDv4(),
    tenant_id       UInt32,
    event_type      LowCardinality(String),
    source          LowCardinality(String),
    details         String,
    event_time      DateTime64(3) DEFAULT now64(3),
    created_at      DateTime64(3) DEFAULT now64(3)
) ENGINE = MergeTree()
PARTITION BY (tenant_id, toYYYYMM(event_time))
ORDER BY (tenant_id, event_type, event_time, event_id)
TTL toDateTime(event_time) + INTERVAL 90 DAY DELETE
SETTINGS index_granularity = 8192;
-- +goose StatementEnd

-- +goose Down
DROP TABLE IF EXISTS events;
