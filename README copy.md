# Data Lens - Microservices Ecosystem

Data Lens is an Enterprise Text-to-SQL & Schema RAG Platform structured into microservices.

---

## 🏗️ Architecture & Directories

- [`frontend/`](./frontend) — Web UI (Nginx, Markdown rendering, QueryCraft Studio)
- [`rag-service/`](./rag-service) — Python RAG API (ChromaDB Vector DB + Azure OpenAI)
- [`auth/`](./auth) — Python Flask Authentication API (JWT + Role RBAC)
- [`backend/`](./backend) — Spring Boot Core API (AST SELECT Guards, SQL Generation)

---

## ⚡ Local Orchestration with Docker Compose

Run all services together locally:

```bash
# Start full ecosystem
docker-compose up --build -d

# View status
docker-compose ps

# Stop all services
docker-compose down
```

### Access Local Services:
- **Frontend UI**: [http://localhost:8080](http://localhost:8080)
- **RAG Service**: [http://localhost:8050](http://localhost:8050)
- **Auth Service**: [http://localhost:5001](http://localhost:5001)
- **Backend Service**: [http://localhost:8081](http://localhost:8081)

---

## ☁️ GCP Cloud Run Deployment Quick Reference

Each service contains its own `README.md` with step-by-step GCP Cloud Run instructions:

1. [Frontend Deployment Guide](./frontend/README.md)
2. [RAG Service Deployment Guide](./rag-service/README.md)
3. [Auth Service Deployment Guide](./auth/README.md)
4. [Backend Service Deployment Guide](./backend/README.md)
