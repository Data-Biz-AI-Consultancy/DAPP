-- config: durable agent soul / system-prompt store (authenticated /config HTTP)
-- Separate from /memory vector schemas, /state KV, and file-based /skills packages.

CREATE TABLE IF NOT EXISTS config.soul (
	instance_id TEXT NOT NULL,
	payload JSONB NOT NULL,
	updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	PRIMARY KEY (instance_id)
);
