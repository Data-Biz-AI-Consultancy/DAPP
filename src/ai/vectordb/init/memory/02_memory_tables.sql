-- staging: agent HTTP ingest (POST /memory/ingest)
CREATE TABLE IF NOT EXISTS staging.agent_memories (
	id VARCHAR(255),
	title VARCHAR(1024),
	content TEXT,
	cleaned_content TEXT,
	category VARCHAR(255),
	metadata JSONB,
	-- Who wrote this row (required): stable id + display label
	ingested_by VARCHAR(255) NOT NULL,
	ingested_by_name VARCHAR(255) NOT NULL,
	content_hash VARCHAR(64) PRIMARY KEY,
	processed INTEGER DEFAULT 0,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS staging_agent_memories_ingested_by_idx
	ON staging.agent_memories (ingested_by);

-- embeddings: vector embeddings for RAG (768-dim, HuggingFace-compatible)
-- Types/functions live in schema `extensions` (see 01_extensions_and_schemas.sql).
CREATE TABLE IF NOT EXISTS embeddings.agent_memories (
	id VARCHAR(255) PRIMARY KEY DEFAULT gen_random_uuid()::text,
	content TEXT,
	metadata JSONB,
	embedding extensions.vector(768),
	source_id VARCHAR(255) GENERATED ALWAYS AS (metadata->>'id') STORED
);

-- embeddings.skills: semantic index for /skills/search (not a MEMORY_SOURCES table)
CREATE TABLE IF NOT EXISTS embeddings.skills (
	name TEXT PRIMARY KEY,
	content TEXT,
	embedding extensions.vector(768),
	metadata JSONB,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- fact: distillation / static entity knowledge
CREATE TABLE IF NOT EXISTS fact.memory_facts (
	id SERIAL PRIMARY KEY,
	entity_name VARCHAR(255) NOT NULL,
	entity_type VARCHAR(100) NOT NULL,
	fact_details TEXT NOT NULL,
	source_table VARCHAR(100) NOT NULL,
	source_id VARCHAR(255) NOT NULL,
	confidence NUMERIC,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- episodic: event / touchpoint log
CREATE TABLE IF NOT EXISTS episodic.memory_events (
	id SERIAL PRIMARY KEY,
	event_name VARCHAR(255) NOT NULL,
	event_description TEXT NOT NULL,
	event_timestamp TIMESTAMP WITH TIME ZONE,
	actors JSONB,
	source_table VARCHAR(100) NOT NULL,
	source_id VARCHAR(255) NOT NULL,
	outcome TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
