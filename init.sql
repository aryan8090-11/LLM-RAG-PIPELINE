-- Initialize the RAG database
-- This script is run when the PostgreSQL container starts

-- Create extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- The tables will be created by Alembic migrations
-- This file is mainly for any initial setup or data

-- You can add initial data here if needed
-- For example, creating a default admin user or configuration data