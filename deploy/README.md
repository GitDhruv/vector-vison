# 🚀 DataLens GCP Terminal Deployment Guide

This guide explains how to build and deploy all 4 DataLens microservices (`auth-service`, `rag-service`, `gcs-service`, `datalens-ui`) directly to **GCP Cloud Run** using your terminal and **GCP Cloud Build**.

---

## ⏰ When Should You Run This Deployment?

Run these deployment steps **after you commit and push your code** to your branch (or `main` branch) in the `vector-vision` repository, or whenever you want to deploy a fresh live build to Google Cloud Platform.

---

## 🛠️ Step 1: Push Your Local Code to GitHub

First, commit and push your changes to your git branch:

```bash
git add .
git commit -m "feat: Update DataLens microservices & deployment config"
git push origin <your-branch-name>
```

---

## 🚀 Step 2: Run 1-Click Terminal Deployment

Navigate to the root of your project directory (`vector-vision`) and run this single command in your terminal:

```bash
$HOME/google-cloud-sdk/bin/gcloud builds submit --config=cloudbuild.yaml --project=hack-team-vector-vison
```

*(Note: If `gcloud` is in your system PATH, you can simply run `gcloud builds submit --config=cloudbuild.yaml --project=hack-team-vector-vison`)*

### 🔍 What this command automatically performs in GCP:
1. Packages your code and securely uploads it to GCP Cloud Build.
2. Builds 4 production Docker images:
   - `datalens-repo/auth-service`
   - `datalens-repo/rag-service`
   - `datalens-repo/gcs-service`
   - `datalens-repo/datalens-ui`
3. Pushes the Docker images to GCP Artifact Registry (`europe-west3-docker.pkg.dev/hack-team-vector-vison/datalens-repo/...`).
4. Automatically updates and deploys all 4 microservices on live **GCP Cloud Run** endpoints!

---

## 🌐 Step 3: Get Live Deployed Service URLs

Once the build finishes, view the live URLs for your deployed Cloud Run services by running:

```bash
$HOME/google-cloud-sdk/bin/gcloud run services list --project=hack-team-vector-vison --region=europe-west3
```

You will see the HTTPS URLs for:
- `datalens-ui` (Web Frontend)
- `auth-service` (Authentication Microservice)
- `rag-service` (RAG Vector Search Microservice)
- `gcs-service` (GCS File Uploader Microservice)

---

## 📋 Troubleshooting & Quick Verification

To check real-time deployment logs in GCP:

```bash
$HOME/google-cloud-sdk/bin/gcloud builds list --project=hack-team-vector-vison --limit=5
```
