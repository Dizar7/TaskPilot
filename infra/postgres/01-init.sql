CREATE EXTENSION IF NOT EXISTS vector;

SELECT 'CREATE DATABASE taskpilot_test OWNER taskpilot'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'taskpilot_test')\gexec

\connect taskpilot_test
CREATE EXTENSION IF NOT EXISTS vector;
