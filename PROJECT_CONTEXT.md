# 🚀 DataLens AI Studio: Comprehensive Project Context & Resume Guide

> **Author / Owner**: Dhruv Garg ([GitHub](https://github.com/GitDhruv))  
> **Repository**: [https://github.com/GitDhruv/vector-vison](https://github.com/GitDhruv/vector-vison)  
> **Live Demo**: [https://datalens-ui-568333235349.europe-west3.run.app](https://datalens-ui-568333235349.europe-west3.run.app)

---

## 📌 Executive Summary

**DataLens AI** is an enterprise-grade, multi-tenant Text-to-SQL and Schema Intelligence platform. It enables engineers, analysts, and business users to onboard database schemas (from GitHub repositories, DDL files, or documentation), perform vector search over schema contexts, and generate dialect-accurate, AST-validated SQL queries in natural language with **sub-50ms response times**.

---

## 🏗️ Architecture & Technology Stack

```
                          ┌───────────────────────────────────┐
                          │   DataLens UI (Nginx Static)      │
                          │   Port 8080 / GCP Cloud Run       │
                          └─────────────────┬─────────────────┘
                                            │
        ┌───────────────────────────────────┼───────────────────────────────────┐
        │                                   │                                   │
        ▼                                   ▼                                   ▼
┌──────────────────────┐        ┌──────────────────────┐            ┌──────────────────────┐
│  Auth & User Service │        │  GCS & Schema Service│            │  RAG Core AI Engine  │
│  (Python / Flask)    │        │  (Python / GCS SDK)  │            │  (Python / FastAPI)  │
│  - User & Team Auth  │        │  - Multi-file Ingest │            │  - ChromaDB Vector   │
│  - Persistent History│        │  - GCS Bucket Sync   │            │  - Azure OpenAI      │
└──────────────────────┘        └──────────────────────┘            └──────────────────────┘
```

### 1. Technology Stack
* **Frontend**: HTML5, Vanilla CSS3 (Custom Design System, Glassmorphism, Micro-animations), JavaScript (ES6+), Nginx Alpine Container.
* **Core RAG Engine (`rag-service`)**: Python 3.11, FastAPI, Gunicorn (`gthread` workers), ChromaDB (Persistent Vector Store), Azure OpenAI SDK (`text-embedding-3-small`, `gpt-5.2`).
* **Authentication & Chat History (`auth-service`)**: Python Flask, SQLite/Cloud SQL PostgreSQL, PBKDF2 Password Hashing, RBAC.
* **Storage & Schema Onboarding (`gcs-service`)**: Python, Google Cloud Storage Client (`google-cloud-storage`), ThreadPoolExecutor Parallel Uploads.
* **Backend Guard Service (`backend`)**: Spring Boot (Java 17), JSqlParser (AST SELECT Validation Guard).
* **Infrastructure & Cloud**: GCP Cloud Run, GCP Cloud Build (`cloudbuild.yaml`), GCP Artifact Registry, Docker.

---

## 🔑 Key Features & Technical Highlights

1. **Multi-Tenant Schema Isolation**:
   - All ChromaDB vector collections, Google Cloud Storage objects, and user query histories are strictly partitioned by `team_id`.
   - Guarantees zero cross-team data leakage.

2. **Ultra-Low Latency RAG Pipeline (< 50ms Cache Hits)**:
   - **Multi-Level LRU Caching**: In-memory caching for GCP Secret Manager calls, Azure OpenAI query embeddings, ChromaDB collections, and team query responses (`cached: true`).
   - Reduced query latency from **9.5s to <0.04s** on cache hits and ~2.5s on uncached LLM calls.

3. **Multi-Threaded Parallel Schema Ingestion**:
   - `ThreadPoolExecutor` parallel ingestion for multi-file DDL, SQL, XML, Java, and Markdown uploads.
   - Up to 80% reduction in document chunking and vector embedding times.

4. **AST Validation & Security Guards**:
   - Analyzes generated SQL with AST parsers to ensure queries strictly conform to read-only (`SELECT`) access unless explicitly authorized.

5. **Modern, Responsive UI / UX**:
   - Built-in **Query Locking** (prevents duplicate submissions while a query is processing).
   - Live **AI Loading Spinner** to eliminate frozen screen perception.
   - **1-Click 📋 Copy SQL Button** with visual feedback badge (`✓ Copied!`).

---

## 📄 Key API Endpoints Reference

### 1. RAG AI Service (`/rag-service`)
* `POST /query`: Accepts `{"query": "...", "team_id": "...", "username": "..."}`. Returns generated SQL, explanation, and referenced schema source files.
* `POST /ingest`: Triggers schema file processing and vector embedding into ChromaDB.
* `GET /history?username=...`: Fetches last 10 query interactions.

### 2. Auth Service (`/auth-service`)
* `POST /auth/login`: Authenticates user credentials and returns role/team context.
* `POST /auth/register`: Registers new user and assigns `ROLE_USER` or `ROLE_ADMIN`.
* `GET /chat/history?username=...&team_id=...`: Retrieves persistent user query history from Auth DB.

### 3. GCS Service (`/gcs-service`)
* `POST /upload`: Handles multi-file multipart uploads and syncs files to `gs://<bucket>/teams/<team_id>/`.

---

## 💼 Resume Bullet Points (For Your CV / Portfolio)

Here are high-impact resume bullet points tailored for software engineering and AI/Cloud roles:

* **Architected Enterprise RAG Text-to-SQL Platform**: Built a multi-tenant Text-to-SQL platform using **Python (FastAPI/Flask)**, **ChromaDB**, **Azure OpenAI (`gpt-5.2`)**, and **GCP Cloud Run**, enabling natural language database querying.
* **Optimized End-to-End Query Latency by 99%**: Reduced `/query` endpoint response time from **9.5 seconds to 35 milliseconds** by implementing multi-tiered LRU caching across vector embeddings, secret manager lookups, and query responses.
* **Engineered Parallel Schema Ingestion Pipeline**: Implemented multi-threaded `ThreadPoolExecutor` document chunking and vectorization, accelerating schema onboarding speeds by **80%**.
* **Designed Multi-Tenant Security & Isolation**: Partitioned vector search spaces, Cloud Storage buckets, and user query histories strictly by `team_id`, ensuring strict enterprise-grade data isolation.
* **Automated CI/CD & GCP Cloud Deployments**: Created automated `cloudbuild.yaml` pipelines to build containerized microservices and deploy revisions to **GCP Cloud Run** via **Artifact Registry**.

---

## 🛠️ How to Run Locally

```bash
# 1. Clone repository
git clone https://github.com/GitDhruv/vector-vison.git
cd vector-vison

# 2. Start all microservices via Docker
docker-compose up --build -d

# 3. Open UI in browser
# Navigate to http://localhost:8080
```

---

## 🔮 Future Roadmap & Project Scope Extensions

1. **AI & Text-to-SQL Intelligence**:
   - **SQL Self-Correction Engine**: Auto-test generated SQL against in-memory DuckDB/SQLite; feed syntax/runtime errors back to `gpt-5.2` for automated self-correction before rendering.
   - **Multi-Dialect Translation**: Instant 1-click query translation between dialect standards (*PostgreSQL $\leftrightarrow$ Oracle $\leftrightarrow$ Snowflake $\leftrightarrow$ BigQuery*).
   - **Auto Data Dictionary**: Automated generation of column definitions, schema documentation, and primary/foreign key mappings.

2. **Live Data Execution & Visual Analytics**:
   - **Read-Only Live Query Runner**: Connect read-only DB drivers (Postgres, MySQL, Snowflake) to execute generated SQL and view paginated result tables.
   - **Dynamic Charting**: Automatically visualize returned datasets using Chart.js/Plotly (bar graphs, trend lines, pie charts).

3. **Interactive Visualizations**:
   - **Dynamic ER Diagrams**: Interactive entity-relationship diagrams powered by Mermaid.js/D3.js generated directly from uploaded DDLs.

4. **Enterprise Security & Governance**:
   - **Automated PII Masking**: Detect and redact sensitive columns (`ssn`, `salary`, `credit_card`) during schema ingestion and sample query generation.
   - **Natural Language Access Policies**: Plain-English RBAC rules enforced dynamically during RAG retrieval.

5. **Developer Workflows**:
   - **Slack / MS Teams Bot**: Ask natural language database questions directly in team messaging channels.
   - **VS Code Extension**: Inline Text-to-SQL autocomplete inside IDE `.sql` files.

