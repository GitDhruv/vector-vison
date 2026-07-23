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

POSTGRES_HOST = os.environ.get("POSTGRES_HOST")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "datalens")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")

def is_postgres():
    return bool(POSTGRES_HOST)

def get_db_connection():
    if POSTGRES_HOST:
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            conn = psycopg2.connect(
                host=POSTGRES_HOST,
                database=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASSWORD,
                port=POSTGRES_PORT,
                cursor_factory=RealDictCursor
            )
            return conn
        except Exception as e:
            logger.warning(f"Could not connect to Postgres at {POSTGRES_HOST}: {e}. Fallback to SQLite.")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def execute_query(conn, query_sql, params=()):
    cursor = conn.cursor()
    if is_postgres():
        pg_sql = query_sql.replace("?", "%s")
        cursor.execute(pg_sql, params)
    else:
        cursor.execute(query_sql, params)
    return cursor

def fetchall_query(conn, query_sql, params=()):
    cursor = conn.cursor()
    if is_postgres():
        pg_sql = query_sql.replace("?", "%s")
        cursor.execute(pg_sql, params)
        return cursor.fetchall()
    else:
        cursor.execute(query_sql, params)
        return cursor.fetchall()

def fetchone_query(conn, query_sql, params=()):
    cursor = conn.cursor()
    if is_postgres():
        pg_sql = query_sql.replace("?", "%s")
        cursor.execute(pg_sql, params)
        return cursor.fetchone()
    else:
        cursor.execute(query_sql, params)
        return cursor.fetchone()

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    create_teams = """
    CREATE TABLE IF NOT EXISTS teams (
        team_id VARCHAR(50) PRIMARY KEY,
        team_name VARCHAR(100) NOT NULL UNIQUE,
        created_at TEXT NOT NULL
    );
    """

    create_users = """
    CREATE TABLE IF NOT EXISTS users (
        user_id VARCHAR(50) PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        email VARCHAR(100) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL DEFAULT 'ROLE_USER',
        team_id VARCHAR(50) NOT NULL,
        created_at TEXT NOT NULL
    );
    """

    create_files = """
    CREATE TABLE IF NOT EXISTS team_files (
        file_id VARCHAR(50) PRIMARY KEY,
        team_id VARCHAR(50) NOT NULL,
        file_name VARCHAR(255) NOT NULL,
        gcs_uri VARCHAR(512) NOT NULL,
        file_type VARCHAR(50) NOT NULL,
        file_size_bytes BIGINT NOT NULL DEFAULT 0,
        uploaded_by_user_id VARCHAR(50) NOT NULL,
        created_at TEXT NOT NULL
    );
    """

    create_history = """
    CREATE TABLE IF NOT EXISTS user_chat_history (
        history_id VARCHAR(50) PRIMARY KEY,
        username VARCHAR(50) NOT NULL,
        team_id VARCHAR(50) NOT NULL,
        team_name VARCHAR(100),
        user_query TEXT NOT NULL,
        ai_response TEXT NOT NULL,
        sources_json TEXT,
        created_at TEXT NOT NULL
    );
    """

    for stmt in [create_teams, create_users, create_files, create_history]:
        cursor.execute(stmt)

    now = datetime.datetime.utcnow().isoformat()
    teams_to_seed = [
        ("team-alpha", "Team Alpha"),
        ("team-finance", "Team Finance"),
        ("team-engineering", "Team Engineering")
    ]
    for tid, tname in teams_to_seed:
        try:
            execute_query(conn, "INSERT INTO teams (team_id, team_name, created_at) VALUES (?, ?, ?) ON CONFLICT DO NOTHING", (tid, tname, now))
        except Exception:
            pass

    users_to_seed = [
        ("user-admin-1", "admin", "admin@datalens.ai", generate_password_hash("admin123"), "ROLE_ADMIN", "team-alpha"),
        ("user-std-1", "user", "user@datalens.ai", generate_password_hash("user123"), "ROLE_USER", "team-alpha")
    ]
    for uid, uname, email, phash, role, tid in users_to_seed:
        try:
            execute_query(conn, "INSERT INTO users (user_id, username, email, password_hash, role, team_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING", 
                          (uid, uname, email, phash, role, tid, now))
        except Exception:
            pass

    conn.commit()
    conn.close()
    logger.info("Auth Service DB Initialized successfully.")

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
    user = fetchone_query(conn, """
        SELECT u.*, t.team_name 
        FROM users u 
        JOIN teams t ON u.team_id = t.team_id 
        WHERE u.username = ?
    """, (username,))
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    token = generate_jwt_token(user["username"], user["role"], user["team_id"], user["team_name"])
    logger.info(f"User '{username}' logged in successfully for team '{user['team_name']}'")

    return jsonify({
        "token": token,
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "team_id": user["team_id"],
        "team_name": user["team_name"]
    }), 200

# ------------------------------------------------------------------
# Register Endpoint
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
    existing = fetchone_query(conn, "SELECT * FROM users WHERE username = ? OR email = ?", (username, email))
    if existing:
        conn.close()
        return jsonify({"error": "Username or email already exists"}), 400

    team = fetchone_query(conn, "SELECT * FROM teams WHERE team_name = ?", (team_name,))
    now = datetime.datetime.utcnow().isoformat()

    if team:
        team_id = team["team_id"]
    else:
        team_id = f"team-{uuid.uuid4().hex[:8]}"
        execute_query(conn, "INSERT INTO teams (team_id, team_name, created_at) VALUES (?, ?, ?)", (team_id, team_name, now))

    role = "ROLE_ADMIN" if requested_role in ["admin", "ROLE_ADMIN"] else "ROLE_USER"
    user_id = f"user-{uuid.uuid4().hex[:8]}"
    email = email or f"{username}@{team_name.lower().replace(' ', '')}.com"
    password_hash = generate_password_hash(password)

    execute_query(conn, """
        INSERT INTO users (user_id, username, email, password_hash, role, team_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, username, email, password_hash, role, team_id, now))

    conn.commit()
    conn.close()

    token = generate_jwt_token(username, role, team_id, team_name)

    return jsonify({
        "token": token,
        "username": username,
        "email": email,
        "role": role,
        "team_id": team_id,
        "team_name": team_name
    }), 201

# ------------------------------------------------------------------
# User Chat History Endpoints (Max 10 per user/team)
# ------------------------------------------------------------------
@app.route("/chat/history", methods=["GET", "POST", "DELETE"])
def chat_history_db():
    try:
        if request.method == "GET":
            username = request.args.get("username", "guest")
            team_id = request.args.get("team_id")
            
            conn = get_db_connection()
            if team_id:
                rows = fetchall_query(conn, """
                    SELECT history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at
                    FROM user_chat_history
                    WHERE username = ? AND team_id = ?
                    ORDER BY created_at DESC
                    LIMIT 10
                """, (username, team_id))
            else:
                rows = fetchall_query(conn, """
                    SELECT history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at
                    FROM user_chat_history
                    WHERE username = ?
                    ORDER BY created_at DESC
                    LIMIT 10
                """, (username,))
            conn.close()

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
            execute_query(conn, """
                INSERT INTO user_chat_history 
                (history_id, username, team_id, team_name, user_query, ai_response, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (history_id, username, team_id, team_name, query, answer, sources_json, now))

            execute_query(conn, """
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
            execute_query(conn, "DELETE FROM user_chat_history WHERE username = ?", (username,))
            conn.commit()
            conn.close()
            return jsonify({"status": "cleared", "username": username}), 200

    except Exception as e:
        logger.exception("Error handling DB chat history")
        return jsonify({"error": str(e)}), 500

# ------------------------------------------------------------------
# Admin Users List
# ------------------------------------------------------------------
@app.route("/admin/users", methods=["GET"])
def get_users():
    conn = get_db_connection()
    users = fetchall_query(conn, """
        SELECT u.username, u.email, u.role, u.team_id, t.team_name, u.created_at
        FROM users u
        JOIN teams t ON u.team_id = t.team_id
        ORDER BY u.created_at DESC
    """)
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
    user_count = fetchone_query(conn, "SELECT COUNT(*) as cnt FROM users")["cnt"]
    team_count = fetchone_query(conn, "SELECT COUNT(*) as cnt FROM teams")["cnt"]
    file_count = fetchone_query(conn, "SELECT COUNT(*) as cnt FROM team_files")["cnt"]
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
