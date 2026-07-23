# Data Lens - Frontend Web UI Service

This directory contains the Nginx-hosted static Web UI featuring real-time SQL generation, schema visualization, Markdown rendering, and direct RAG service integration.

---

## 🚀 Local Deployment with Docker (3 Steps)

### Step 1: Remove existing container (if running)
```bash
docker rm -f datalens-ui
```

### Step 2: Build the Docker image
```bash
docker build -t datalens-ui:latest ./frontend
```

### Step 3: Run the container
```bash
docker run -d -p 8080:80 --name datalens-ui datalens-ui:latest
```

Open **[http://localhost:8080](http://localhost:8080)** in your web browser.

---

## ☁️ Deployment to GCP Cloud Run

### Option 1: Direct Deployment via `gcloud` CLI
```bash
# Navigate to frontend directory
cd frontend

# Deploy to Cloud Run
gcloud run deploy datalens-ui \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

### Option 2: Deploy Container via GCP Artifact Registry
```bash
# Build & tag image for Artifact Registry
docker build -t us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/datalens-ui:latest .

# Push image to GCP
docker push us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/datalens-ui:latest

# Deploy container to Cloud Run
gcloud run deploy datalens-ui \
  --image us-central1-docker.pkg.dev/YOUR_PROJECT_ID/datalens/datalens-ui:latest \
  --region us-central1 \
  --allow-unauthenticated
```

---

## 🛠️ Useful Management Commands

- **View Logs**:
  ```bash
  docker logs -f datalens-ui
  ```

- **Stop Container**:
  ```bash
  docker stop datalens-ui
  ```
