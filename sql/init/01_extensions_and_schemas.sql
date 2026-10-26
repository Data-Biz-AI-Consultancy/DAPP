-- DAPP VectorDB bootstrap (fresh empty store; no Jager DB migration)
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS m_staging;
CREATE SCHEMA IF NOT EXISTS m_fact;
CREATE SCHEMA IF NOT EXISTS m_episodic;
CREATE SCHEMA IF NOT EXISTS m_embeddings;
