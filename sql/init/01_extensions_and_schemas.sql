-- DAPP VectorDB bootstrap (fresh empty store; no Jager DB migration).
-- Extensions live in `extensions`; memory schemas are m_*. The default `public`
-- schema is removed — it is unused for this database.

CREATE SCHEMA IF NOT EXISTS extensions;

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE SCHEMA IF NOT EXISTS m_staging;
CREATE SCHEMA IF NOT EXISTS m_fact;
CREATE SCHEMA IF NOT EXISTS m_episodic;
CREATE SCHEMA IF NOT EXISTS m_embeddings;

-- Resolve extension types/functions without relying on `public`.
DO $$
BEGIN
  EXECUTE format(
    'ALTER DATABASE %I SET search_path TO "$user", extensions, m_staging, m_embeddings, m_fact, m_episodic',
    current_database()
  );
END
$$;

DROP SCHEMA IF EXISTS public CASCADE;
