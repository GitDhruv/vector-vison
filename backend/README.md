# Data Lens - Backend Spring Boot Core Service

This directory contains the Spring Boot Java core backend service powering projects, AST SELECT validation guards, DB integrations, and SQL generation orchestration.

---

## 🚀 Local Deployment with Docker (3 Steps)

### Step 1: Remove existing container (if running)
```bash
docker rm -f backend-service
```

### Step 2: Build the Docker image
```bash
docker build -t backend-service:latest ./backend
```

### Step 3: Run the container
```bash
docker run -d -p 8081:8080 --name backend-service --env-file .env backend-service:latest
```

---

## ☁️ Deployment to GCP Cloud Run

### Option 1: Direct Deployment via `gcloud` CLI
```bash
# Navigate to backend directory
cd backend

# Deploy to Cloud Run
gcloud run deploy backend-service \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 2
```

### Option 2: Deploy Container via GCP Artifact Registry
```bash
# Build & tag image for Artifact Registry
docker build -t us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/backend-service:latest .

# Push image to GCP
docker push us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/backend-service:latest

# Deploy container to Cloud Run
gcloud run deploy backend-service \
  --image us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/backend-service:latest \
  --region us-central1 \
  --allow-unauthenticated
```
