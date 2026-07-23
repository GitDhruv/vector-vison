import os
import jwt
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

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "querycraft_super_secret_jwt_key_2026")

# Pre-populated in-memory / persistent user store
USERS_DB = {
    "admin": {
        "username": "admin",
        "email": "admin@querycraft.ai",
        "password_hash": generate_password_hash("admin123"),
        "role": "ROLE_ADMIN"
    },
    "user": {
        "username": "user",
        "email": "user@querycraft.ai",
        "password_hash": generate_password_hash("user123"),
        "role": "ROLE_USER"
    }
}

def generate_jwt_token(username, role):
    payload = {
        "sub": username,
        "role": role,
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

    user = USERS_DB.get(username)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    token = generate_jwt_token(user["username"], user["role"])
    logger.info(f"User '{username}' logged in successfully with role '{user['role']}'")

    return jsonify({
        "token": token,
        "username": user["username"],
        "email": user["email"],
        "role": user["role"]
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

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    if username in USERS_DB:
        return jsonify({"error": f"Username '{username}' already exists"}), 409

    # Normalize role
    role = "ROLE_ADMIN" if requested_role in ["admin", "ROLE_ADMIN"] else "ROLE_USER"

    USERS_DB[username] = {
        "username": username,
        "email": email or f"{username}@querycraft.ai",
        "password_hash": generate_password_hash(password),
        "role": role
    }

    token = generate_jwt_token(username, role)
    logger.info(f"New user registered: '{username}' with role '{role}'")

    return jsonify({
        "token": token,
        "username": username,
        "email": USERS_DB[username]["email"],
        "role": role
    }), 201

# ------------------------------------------------------------------
# Admin Users List
# ------------------------------------------------------------------
@app.route("/admin/users", methods=["GET"])
def get_users():
    users_list = [
        {"username": u["username"], "email": u["email"], "role": u["role"]}
        for u in USERS_DB.values()
    ]
    return jsonify(users_list), 200

# ------------------------------------------------------------------
# Admin Metrics
# ------------------------------------------------------------------
@app.route("/admin/metrics", methods=["GET"])
def get_metrics():
    return jsonify({
        "totalQueries": 128,
        "totalUsers": len(USERS_DB),
        "activeIndexes": 4,
        "systemStatus": "OPERATIONAL"
    }), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    logger.info(f"Starting Auth Service on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=False)
