-- 5. User Chat History Table (Max 10 per user/team)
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
