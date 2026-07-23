-- 1. Teams Table
CREATE TABLE IF NOT EXISTS teams (
    team_id VARCHAR(50) PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Users Table (Mapped to Team & Role)
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'ROLE_USER', -- 'ROLE_ADMIN' or 'ROLE_USER'
    team_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_users_team FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE RESTRICT,
    CONSTRAINT chk_users_role CHECK (role IN ('ROLE_ADMIN', 'ROLE_USER'))
);

CREATE INDEX idx_users_team ON users(team_id);
CREATE INDEX idx_users_username ON users(username);

-- 3. Team Files Table (GCS File Tracking)
CREATE TABLE IF NOT EXISTS team_files (
    file_id VARCHAR(50) PRIMARY KEY,
    team_id VARCHAR(50) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    gcs_uri VARCHAR(512) NOT NULL, -- e.g. gs://datalens-bucket/teams/team-alpha/files/01_schema.sql
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT NOT NULL DEFAULT 0,
    uploaded_by_user_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_team_files_team FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE CASCADE,
    CONSTRAINT fk_team_files_user FOREIGN KEY (uploaded_by_user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE INDEX idx_team_files_team ON team_files(team_id);

-- 4. Initial Seed Teams
INSERT INTO teams (team_id, team_name) VALUES 
('team-alpha', 'Team Alpha'),
('team-finance', 'Team Finance')
ON CONFLICT (team_id) DO NOTHING;
