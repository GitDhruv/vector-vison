# Data Lens - Auth Microservice (`auth-service`)

This microservice handles user authentication, registration, password security, JWT token issuance, and Role-Based Access Control (RBAC) for the Data Lens platform.

---

## 🔐 Authentication Method & Security Architecture

### 1. **JSON Web Tokens (JWT)**
- **Standard**: Uses `HS256` (HMAC with SHA-256) signature algorithm via `PyJWT`.
- **Payload Structure**:
  ```json
  {
    "sub": "admin",
    "role": "ROLE_ADMIN",
    "iat": 1784836636,
    "exp": 1784923036
  }
  ```
- **Expiration**: Tokens are valid for **24 hours** from issuance.
- **Stateless Verification**: Downstream services validate claims statelessly using the shared `JWT_SECRET_KEY`.

### 2. **Password Hashing**
- Passwords are never stored in plaintext.
- Passwords are hashed using `werkzeug.security.generate_password_hash` (PBKDF2 / SHA256 with random salt).
- Verification uses `check_password_hash` to protect against timing attacks.

### 3. **Role-Based Access Control (RBAC)**
- **`ROLE_ADMIN`**: Full platform permissions (Access to Admin Panel, User List, Metrics, and Project Creation).
- **`ROLE_USER`**: Standard query and schema exploration permissions.

---

## 🚀 How to Deploy on Local Machine

### Option A: Deploy using Docker (Recommended)

#### Step 1: Remove any existing container
```bash
docker rm -f auth-service
```

#### Step 2: Build the Docker image
```bash
docker build -t auth-service:latest ./auth
```

#### Step 3: Run the container
```bash
docker run -d -p 5001:5001 --name auth-service --env-file .env auth-service:latest
```

---

### Option B: Deploy natively with Python

#### Step 1: Create a virtual environment & activate
```bash
cd auth
python3 -m venv venv
source venv/bin/activate
```

#### Step 2: Install dependencies
```bash
pip install -r requirements.txt
```

#### Step 3: Start the service
```bash
export PORT=5001
export JWT_SECRET_KEY="your_secret_key_here"
python app/api.py
```

---

## 🧪 Testing the Service (cURL Examples)

### 1. Health Check
```bash
curl http://localhost:5001/health
```

### 2. Login (Admin Preset)
```bash
curl -X POST http://localhost:5001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

### 3. Register New Account
```bash
curl -X POST http://localhost:5001/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "developer",
    "email": "dev@company.com",
    "password": "securepassword123",
    "role": "user"
  }'
```

### 4. Fetch Users List (Admin)
```bash
curl http://localhost:5001/admin/users
```

### 5. Fetch System Metrics
```bash
curl http://localhost:5001/admin/metrics
```
