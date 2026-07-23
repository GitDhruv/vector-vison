# 🚀 Vector Vision GCP Cloud Build Deployment Guide

This document outlines the step-by-step procedure to automatically build and deploy all 4 microservices (`auth-service`, `rag-service`, `gcs-service`, `datalens-ui`) to **GCP Cloud Run** using **GCP Cloud Build**.

---

## 🛠️ Step 1: Create GCP Artifact Registry Repository (One-Time Setup)

Run this command in your Mac terminal (or GCP Cloud Shell):

```bash
gcloud artifacts repositories create datalens-repo \
    --repository-format=docker \
    --location=europe-west3 \
    --description="Docker repository for DataLens microservices" \
    --project=hack-team-vector-vison
```

---

## ⚙️ Step 2: Enable Required GCP APIs

Ensure Cloud Build and Cloud Run APIs are enabled:

```bash
gcloud services enable cloudbuild.googleapis.com run.googleapis.com artifactregistry.googleapis.com --project=hack-team-vector-vison
```

---

## 🔐 Step 3: Grant Cloud Build Deployment Permissions

Grant Cloud Build service account permission to deploy to Cloud Run:

```bash
PROJECT_NUMBER=$(gcloud projects describe hack-team-vector-vison --format='value(projectNumber)')

gcloud projects add-iam-policy-binding hack-team-vector-vison \
    --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
    --role="roles/run.admin"

gcloud projects add-iam-policy-binding hack-team-vector-vison \
    --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
    --role="roles/iam.serviceAccountUser"
```

---

## 🔗 Step 4: Connect GitHub Repo (`vector-vision`) to GCP Cloud Build

1. Open **[GCP Console -> Cloud Build -> Triggers](https://console.cloud.google.com/cloud-build/triggers?project=hack-team-vector-vison)**.
2. Click **Create Trigger**:
   - **Name**: `vector-vision-deploy-trigger`
   - **Event**: `Push to a branch`
   - **Source / Repository**: Select `2nd gen` -> Connect Repository -> Select your GitHub repository **`vector-vision`**.
   - **Branch**: `.*` (or your active branch, e.g. `main` or `feature/dhruv`)
   - **Configuration**: `Cloud Build configuration file (yaml or json)`
   - **Location**: Repository -> `/cloudbuild.yaml`
3. Click **Create**.

---

## 🚀 Step 5: Manual Trigger or Git Push

To test deployment immediately without pushing to GitHub, run:

```bash
gcloud builds submit --config=cloudbuild.yaml --project=hack-team-vector-vison
```

Or simply push code to your branch:

```bash
git add .
git commit -m "feat: Add Cloud Build multi-service pipeline"
git push origin <your-branch>
```

Cloud Build will automatically:
1. Build container images for `auth-service`, `rag-service`, `gcs-service`, and `datalens-ui`.
2. Push all images to Artifact Registry (`europe-west3-docker.pkg.dev/hack-team-vector-vison/querycraft-repo/...`).
3. Deploy all 4 microservices to live GCP Cloud Run endpoints!
