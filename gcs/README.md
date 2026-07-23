# Data Lens - GCS File Uploader Microservice (`gcs-service`)

This microservice provides team-isolated file uploads to Google Cloud Storage (`gs://<BUCKET_NAME>/teams/{team_id}/files/filename`), file listing, deletion, and auto-triggering RAG re-indexing.

---

## 🚀 How to Build and Run locally with Docker

### Step 1: Build Docker Image
```bash
docker build -t gcs-service:latest ./gcs
```

### Step 2: Run Container
```bash
docker run -d -p 5002:5002 --name gcs-service --env-file .env gcs-service:latest
```

---

## ☁️ Deployment to GCP Cloud Run

```bash
cd gcs
gcloud run deploy gcs-service \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GCS_BUCKET_NAME=your-gcs-bucket-name,GCP_PROJECT_ID=your-gcp-project-id
```

---

## 🧪 Endpoints

- **Health Check**: `GET /health`
- **Upload File**: `POST /upload` (Multipart form-data with `file`, `team_id`, `user_id`)
- **List Team Files**: `GET /files/<team_id>`
- **Delete Team File**: `DELETE /files/<team_id>/<filename>`
