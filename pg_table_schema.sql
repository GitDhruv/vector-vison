-- ====================================================================
-- DataLens AI Studio - PostgreSQL Table Schemas & Inspection Queries
-- ====================================================================
-- Database: datalens / Postgres
-- Target Tables:
--   1. teams
--   2. users
--   3. team_files
--   4. user_chat_history
-- ====================================================================

----------------------------------------------------------------------
-- SECTION 1: TABLE CREATION SCHEMAS (DDL)
----------------------------------------------------------------------

-- 1. Teams Table
CREATE TABLE IF NOT EXISTS teams (
    team_id VARCHAR(50) PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'ROLE_USER',
    team_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_users_team FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE RESTRICT,
    CONSTRAINT chk_users_role CHECK (role IN ('ROLE_ADMIN', 'ROLE_USER'))
);

CREATE INDEX IF NOT EXISTS idx_users_team ON users(team_id);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

-- 3. Team Files Table
CREATE TABLE IF NOT EXISTS team_files (
    file_id VARCHAR(50) PRIMARY KEY,
    team_id VARCHAR(50) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    gcs_uri VARCHAR(512) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT NOT NULL DEFAULT 0,
    uploaded_by_user_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_team_files_team FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE CASCADE,
    CONSTRAINT fk_team_files_user FOREIGN KEY (uploaded_by_user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_team_files_team ON team_files(team_id);

-- 4. User Chat History Table
CREATE TABLE IF NOT EXISTS user_chat_history (
    history_id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    team_id VARCHAR(50) NOT NULL,
    team_name VARCHAR(100),
    user_query TEXT NOT NULL,
    ai_response TEXT NOT NULL,
    sources_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_chat_history_team FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_chat_history_username ON user_chat_history(username);
CREATE INDEX IF NOT EXISTS idx_chat_history_created_at ON user_chat_history(created_at DESC);


----------------------------------------------------------------------
-- SECTION 2: QUERIES TO INSPECT DATA FOR ALL TABLES
----------------------------------------------------------------------

-- 2.1 Check total row counts across all created tables
SELECT 
    'teams' AS table_name, COUNT(*) AS total_records FROM teams
UNION ALL
SELECT 
    'users' AS table_name, COUNT(*) AS total_records FROM users
UNION ALL
SELECT 
    'team_files' AS table_name, COUNT(*) AS total_records FROM team_files
UNION ALL
SELECT 
    'user_chat_history' AS table_name, COUNT(*) AS total_records FROM user_chat_history;


-- 2.2 View all registered teams
SELECT team_id, team_name, created_at 
FROM teams 
ORDER BY created_at DESC;


-- 2.3 View all users with their associated team names and roles
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.role,
    u.team_id,
    t.team_name,
    u.created_at
FROM users u
LEFT JOIN teams t ON u.team_id = t.team_id
ORDER BY u.created_at DESC;


-- 2.4 View all uploaded team files with uploader user info
SELECT 
    tf.file_id,
    tf.team_id,
    t.team_name,
    tf.file_name,
    tf.file_type,
    tf.file_size_bytes,
    tf.gcs_uri,
    u.username AS uploaded_by,
    tf.created_at
FROM team_files tf
LEFT JOIN teams t ON tf.team_id = t.team_id
LEFT JOIN users u ON tf.uploaded_by_user_id = u.user_id
ORDER BY tf.created_at DESC;


-- 2.5 View user chat history (recent 20 AI interactions)
SELECT 
    history_id,
    username,
    team_id,
    team_name,
    user_query,
    LEFT(ai_response, 100) AS ai_response_preview,
    sources_json,
    created_at
FROM user_chat_history
ORDER BY created_at DESC
LIMIT 20;


----------------------------------------------------------------------
-- SECTION 3: ADVANCED DIAGNOSTIC / SCHEMA INSPECTION QUERIES
----------------------------------------------------------------------

-- 3.1 List all tables and column data types in public schema
SELECT 
    table_name, 
    column_name, 
    data_type, 
    is_nullable, 
    column_default
FROM information_schema.columns
WHERE table_schema = 'public' 
  AND table_name IN ('teams', 'users', 'team_files', 'user_chat_history')
ORDER BY table_name, ordinal_position;


-- 3.2 List all primary keys and foreign keys for created tables
SELECT
    tc.table_name, 
    tc.constraint_name, 
    tc.constraint_type,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
  ON tc.constraint_name = kcu.constraint_name
  AND tc.table_schema = kcu.table_schema
LEFT JOIN information_schema.constraint_column_usage AS ccu
  ON ccu.constraint_name = tc.constraint_name
  AND ccu.table_schema = tc.table_schema
WHERE tc.table_schema = 'public'
  AND tc.table_name IN ('teams', 'users', 'team_files', 'user_chat_history')
ORDER BY tc.table_name, tc.constraint_type;
