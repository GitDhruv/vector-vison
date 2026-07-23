# Data Lens - RAG Microservice

This directory contains the Python RAG (Retrieval-Augmented Generation) microservice powered by ChromaDB vector store and Azure OpenAI.

---

## 🚀 Local Deployment with Docker (3 Steps)

### Step 1: Remove existing container (if running)
```bash
docker rm -f rag-service
```

### Step 2: Build the Docker image
```bash
docker build -t rag-service:latest ./rag-service
```

### Step 3: Run the container
```bash
docker run -d -p 8050:5000 --name rag-service --env-file .env -v $(pwd)/rag-service/app/chroma_db:/app/app/chroma_db rag-service:latest
```

---

## ☁️ Deployment to GCP Cloud Run

### Option 1: Direct Deployment via `gcloud` CLI
```bash
# Navigate to rag-service directory
cd rag-service

# Deploy to Cloud Run
gcloud run deploy rag-service \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars AZURE_OPENAI_ENDPOINT=your_endpoint,AZURE_OPENAI_API_VERSION=2024-10-21,AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small,AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-5.2,GCP_PROJECT_ID=your_project_id
```

### Option 2: Deploy Container via GCP Artifact Registry
```bash
# Build & tag image for Artifact Registry
docker build -t us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/rag-service:latest .

# Push image to GCP
docker push us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/rag-service:latest

# Deploy container to Cloud Run
gcloud run deploy rag-service \
  --image us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/rag-service:latest \
  --region us-central1 \
  --allow-unauthenticated
```

---

## 🧪 Ingestion & Query Commands

### 1. Check Container Health
```bash
curl http://localhost:8050/health
```

### 2. Ingest / Re-index Documents into ChromaDB
```bash
curl -X POST http://localhost:8050/ingest
```

### 3. Sample RAG Queries

#### Query 1: Tables for Loans & Repayments
```bash
curl -X POST http://localhost:8050/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What tables exist for loans and repayments?", "top_k": 5}'
```

#### Query 2: Foreign Key Constraints on Transfers
```bash
curl -X POST http://localhost:8050/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the foreign key constraints on the transfers table?", "top_k": 3}'
```

#### Query 3: Customer Profiles & Audit Schema
```bash
curl -X POST http://localhost:8050/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What fields and tables exist for customer profile and audit logs?", "top_k": 5}'
```

---

## 🛠️ Useful Management Commands

- **View Logs**:
  ```bash
  docker logs -f rag-service
  ```

- **Stop Container**:
  ```bash
  docker stop rag-service
  ```
