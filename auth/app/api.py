import os
import sqlite3
import jwt
import uuid
import datetime
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("auth_service")

app = Flask(__name__)
CORS(app)

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "datalens_super_secret_jwt_key_2026")
DB_PATH = os.environ.get("AUTH_DB_PATH", os.path.join(os.path.dirname(__file__), "auth.db"))

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    logger.info(f"Initializing Auth SQLite DB at: {DB_PATH}")
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teams (
        team_id TEXT PRIMARY KEY,
        team_name TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        username TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'ROLE_USER',
        team_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team_files (
        file_id TEXT PRIMARY KEY,
        team_id TEXT NOT NULL,
        file_name TEXT NOT NULL,
        gcs_uri TEXT NOT NULL,
        file_type TEXT NOT NULL,
        file_size_bytes INTEGER NOT NULL DEFAULT 0,
        uploaded_by_user_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (team_id) REFERENCES teams(team_id),
        FOREIGN KEY (uploaded_by_user_id) REFERENCES users(user_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_chat_history (
        history_id TEXT PRIMARY KEY,
        username TEXT NOT NULL,
        team_id TEXT NOT NULL,
        team_name TEXT,
        user_query TEXT NOT NULL,
        ai_response TEXT NOT NULL,
        sources_json TEXT,
        created_at TEXT NOT NULL
    );
    """)

    # Seed Default Teams
    now = datetime.datetime.utcnow().isoformat()
    teams_to_seed = [
        ("team-alpha", "Team Alpha"),
        ("team-finance", "Team Finance"),
        ("team-engineering", "Team Engineering")
    ]
    for tid, tname in teams_to_seed:
        cursor.execute("INSERT OR IGNORE INTO teams (team_id, team_name, created_at) VALUES (?, ?, ?)", (tid, tname, now))

    # Seed Default Admin and User
    users_to_seed = [
        ("user-admin-1", "admin", "admin@datalens.ai", generate_password_hash("admin123"), "ROLE_ADMIN", "team-alpha"),
        ("user-std-1", "user", "user@datalens.ai", generate_password_hash("user123"), "ROLE_USER", "team-alpha")
    ]
    for uid, uname, email, phash, role, tid in users_to_seed:
        cursor.execute("INSERT OR IGNORE INTO users (user_id, username, email, password_hash, role, team_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                       (uid, uname, email, phash, role, tid, now))

    conn.commit()
    conn.close()
    logger.info("Auth SQLite DB Initialized successfully.")

# Run init DB on startup
init_db()

def generate_jwt_token(username, role, team_id, team_name):
    payload = {
        "sub": username,
        "role": role,
        "team_id": team_id,
        "team_name": team_name,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

# ------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "auth-service"}), 200

# ------------------------------------------------------------------
# Login Endpoint
# ------------------------------------------------------------------
@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    conn = get_db_connection()
    user = conn.execute("""
        SELECT u.*, t.team_name 
        FROM users u 
        JOIN teams t ON u.team_id = t.team_id 
        WHERE u.username = ?
    """, (username,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    token = generate_jwt_token(user["username"], user["role"], user["team_id"], user["team_name"])
    logger.info(f"User '{username}' logged in successfully for team '{user['team_name']}' with role '{user['role']}'")

    return jsonify({
        "token": token,
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "team_id": user["team_id"],
        "team_name": user["team_name"]
    }), 200

# ------------------------------------------------------------------
# Register Endpoint (With Team Onboarding)
# ------------------------------------------------------------------
@app.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")
    requested_role = data.get("role", "ROLE_USER")
    team_name = data.get("team_name", "Team Alpha").strip()

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    conn = get_db_connection()
    
    # Check if username or email exists
    existing = conn.execute("SELECT * FROM users WHERE username = ? OR email = ?", (username, email)).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "Username or email already exists"}), 400

    # Ensure Team exists
    team = conn.execute("SELECT * FROM teams WHERE team_name = ?", (team_name,)).fetchone()
    now = datetime.datetime.utcnow().isoformat()

    if team:
        team_id = team["team_id"]
    else:
        team_id = f"team-{uuid.uuid4().hex[:8]}"
        conn.execute("INSERT INTO teams (team_id, team_name, created_at) VALUES (?, ?, ?)", (team_id, team_name, now))
        logger.info(f"Auto-created new team: '{team_name}' ({team_id})")

    role = "ROLE_ADMIN" if requested_role in ["admin", "ROLE_ADMIN"] else "ROLE_USER"
    user_id = f"user-{uuid.uuid4().hex[:8]}"
    email = email or f"{username}@{team_name.lower().replace(' ', '')}.com"
    password_hash = generate_password_hash(password)

    conn.execute("""
        INSERT INTO users (user_id, username, email, password_hash, role, team_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, username, email, password_hash, role, team_id, now))

    conn.commit()
    conn.close()

    token = generate_jwt_token(username, role, team_id, team_name)
    logger.info(f"New user registered: '{username}' mapped to team '{team_name}' ({team_id}) with role '{role}'")

    return jsonify({
        "token": token,
        "username": username,
        "email": email,
        "role": role,
        "team_id": team_id,
        "team_name": team_name
    }), 201

# ------------------------------------------------------------------
# User Chat History Database Endpoints (Max 10 per user/team)
# ------------------------------------------------------------------

@app.route("/chat/history", methods=["GET", "POST", "DELETE"])
def chat_history_db():
    try:
        if request.method == "GET":
            username = request.args.get("username", "guest")
            team_id = request.args.get("team_id")
            
            conn = get_db_connection()
            if team_id:
                rows = conn.execute("""
                    SELECT history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at
                    FROM user_chat_history
                    WHERE username = ? AND team_id = ?
                    ORDER BY created_at DESC
                    LIMIT 10
                """, (username, team_id)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at
                    FROM user_chat_history
                    WHERE username = ?
                    ORDER BY created_at DESC
                    LIMIT 10
                """, (username,)).fetchall()
            conn.close()

            # Reverse rows so they return in chronological order (oldest -> newest)
            history = []
            for r in reversed(rows):
                history.append({
                    "history_id": r["history_id"],
                    "username": r["username"],
                    "team_id": r["team_id"],
                    "team_name": r["team_name"],
                    "query": r["user_query"],
                    "answer": r["ai_response"],
                    "sources_json": r["sources_json"],
                    "created_at": r["created_at"]
                })

            return jsonify({"username": username, "history": history}), 200

        elif request.method == "POST":
            data = request.get_json() or {}
            username = data.get("username", "guest")
            team_id = data.get("team_id", "team-alpha")
            team_name = data.get("team_name", "Team Alpha")
            query = data.get("query")
            answer = data.get("answer")
            sources_json = data.get("sources_json", "[]")

            if not query or not answer:
                return jsonify({"error": "Missing query or answer"}), 400

            history_id = f"hist-{uuid.uuid4().hex[:10]}"
            now = datetime.datetime.utcnow().isoformat()

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_chat_history 
                (history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (history_id, username, team_id, team_name, query, answer, sources_json, now))

            # Maintain strict max 10 records cap per user in DB
            cursor.execute("""
                DELETE FROM user_chat_history 
                WHERE username = ? AND history_id NOT IN (
                    SELECT history_id FROM user_chat_history
                    WHERE username = ?
                    ORDER BY created_at DESC
                    LIMIT 10
                )
            """, (username, username))

            conn.commit()
            conn.close()

            return jsonify({
                "status": "success",
                "history_id": history_id,
                "username": username,
                "team_id": team_id
            }), 201

        elif request.method == "DELETE":
            username = request.args.get("username", "guest")
            conn = get_db_connection()
            conn.execute("DELETE FROM user_chat_history WHERE username = ?", (username,))
            conn.commit()
            conn.close()
            return jsonify({"status": "cleared", "username": username}), 200

    except Exception as e:
        logger.exception("Error handling DB chat history")
        return jsonify({"error": str(e)}), 500

# ------------------------------------------------------------------
# Admin Users & Teams List
# ------------------------------------------------------------------
@app.route("/admin/users", methods=["GET"])
def get_users():
    conn = get_db_connection()
    users = conn.execute("""
        SELECT u.username, u.email, u.role, u.team_id, t.team_name, u.created_at
        FROM users u
        JOIN teams t ON u.team_id = t.team_id
        ORDER BY u.created_at DESC
    """).fetchall()
    conn.close()

    users_list = [
        {
            "username": u["username"],
            "email": u["email"],
            "role": u["role"],
            "team_id": u["team_id"],
            "team_name": u["team_name"],
            "created_at": u["created_at"]
        }
        for u in users
    ]
    return jsonify(users_list), 200

# ------------------------------------------------------------------
# Admin Metrics
# ------------------------------------------------------------------
@app.route("/admin/metrics", methods=["GET"])
def get_metrics():
    conn = get_db_connection()
    user_count = conn.execute("SELECT COUNT(*) as cnt FROM users").fetchone()["cnt"]
    team_count = conn.execute("SELECT COUNT(*) as cnt FROM teams").fetchone()["cnt"]
    file_count = conn.execute("SELECT COUNT(*) as cnt FROM team_files").fetchone()["cnt"]
    conn.close()

    return jsonify({
        "totalUsers": user_count,
        "totalTeams": team_count,
        "totalFiles": file_count,
        "totalQueries": 142,
        "systemStatus": "OPERATIONAL"
    }), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    logger.info(f"Starting Auth Service on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=False)
