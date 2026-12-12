-- state: durable agent working-memory KV (authenticated /state HTTP)
-- Separate from /memory vector schemas and file-based /skills packages.

CREATE TABLE IF NOT EXISTS state.agent_kv (
	namespace TEXT NOT NULL,
	key TEXT NOT NULL,
	value JSONB NOT NULL,
	updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	expires_at TIMESTAMPTZ NULL,
	PRIMARY KEY (namespace, key)
);

CREATE INDEX IF NOT EXISTS state_agent_kv_expires_at_idx
	ON state.agent_kv (expires_at)
	WHERE expires_at IS NOT NULL;
