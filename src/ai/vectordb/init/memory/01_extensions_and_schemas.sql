-- Applied to the `memories` database only (see ../00_create_memories_db.sh).
-- Extensions live in `extensions`; memory schemas are staging / embeddings /
-- fact / episodic. The default `public` schema is removed — unused here.

CREATE SCHEMA IF NOT EXISTS extensions;

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS fact;
CREATE SCHEMA IF NOT EXISTS episodic;
CREATE SCHEMA IF NOT EXISTS embeddings;

-- Resolve extension types/functions without relying on `public`.
DO $$
BEGIN
  EXECUTE format(
    'ALTER DATABASE %I SET search_path TO "$user", extensions, staging, embeddings, fact, episodic',
    current_database()
  );
END
$$;

DROP SCHEMA IF EXISTS public CASCADE;
