import os
import uuid
import datetime
import logging
import requests
import concurrent.futures
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from config import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("gcs_service")

app = Flask(__name__)
CORS(app)

# Ensure local storage directory exists for fallback mode
os.makedirs(config.LOCAL_STORAGE_DIR, exist_ok=True)

def upload_to_gcs(file_obj, destination_blob_name):
    """
    Uploads a file object to Google Cloud Storage.
    Falls back to local disk storage if GCS SDK or credentials are unavailable.
    """
    bucket_name = config.GCS_BUCKET_NAME
    if config.GCP_PROJECT_ID:
        try:
            adc_path = "/root/.config/gcloud/application_default_credentials.json"
            if os.path.exists(adc_path) and "GOOGLE_APPLICATION_CREDENTIALS" not in os.environ:
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = adc_path

            from google.cloud import storage
            client = storage.Client(project=config.GCP_PROJECT_ID)
            bucket = client.bucket(bucket_name)
            blob = bucket.blob(destination_blob_name)
            
            # Reset file pointer and upload
            file_obj.seek(0)
            blob.upload_from_file(file_obj)
            gcs_uri = f"gs://{bucket_name}/{destination_blob_name}"
            logger.info(f"Successfully uploaded file to GCS: {gcs_uri}")
            return gcs_uri, True
        except Exception as e:
            logger.error(f"GCS upload error details: {e}", exc_info=True)

    # Local disk fallback
    local_path = os.path.join(config.LOCAL_STORAGE_DIR, destination_blob_name)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    file_obj.seek(0)
    file_obj.save(local_path)
    gcs_uri = f"gs://{bucket_name}/{destination_blob_name} (Local Cached: {local_path})"
    logger.info(f"Saved file locally to: {local_path}")
    return gcs_uri, False

def delete_from_gcs(destination_blob_name):
    """Deletes a file object from GCS or local fallback storage."""
    if config.GCP_PROJECT_ID:
        try:
            from google.cloud import storage
            client = storage.Client()
            bucket = client.bucket(config.GCS_BUCKET_NAME)
            blob = bucket.blob(destination_blob_name)
            blob.delete()
            logger.info(f"Deleted blob from GCS: {destination_blob_name}")
            return True
        except Exception as e:
            logger.warning(f"GCS delete error: {e}")

    local_path = os.path.join(config.LOCAL_STORAGE_DIR, destination_blob_name)
    if os.path.exists(local_path):
        os.remove(local_path)
        logger.info(f"Deleted local cached file: {local_path}")
        return True
    return False

# ------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "gcs-uploader-service",
        "bucket": config.GCS_BUCKET_NAME,
        "gcp_project": config.GCP_PROJECT_ID or "NOT_SET (Local Storage Fallback)"
    }), 200

# ------------------------------------------------------------------
# File Upload Endpoint
# ------------------------------------------------------------------
def process_single_file(file_item, team_id, user_id):
    if not file_item or file_item.filename == "":
        return None

    filename = secure_filename(file_item.filename)
    file_id = f"file-{uuid.uuid4().hex[:8]}"
    destination_blob_name = f"teams/{team_id}/files/{filename}"

    # Read content before upload so file pointer offset is clean
    file_item.seek(0)
    file_bytes = file_item.read()
    if filename.lower().endswith(".pdf"):
        try:
            import io
            import pypdf
            pdf_reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            file_content = "\n".join([page.extract_text() or "" for page in pdf_reader.pages])
            logger.info(f"Extracted {len(file_content)} chars from PDF file '{filename}'")
        except Exception as pe:
            logger.error(f"Error parsing PDF '{filename}': {pe}")
            file_content = file_bytes.decode("utf-8", errors="ignore")
    else:
        file_content = file_bytes.decode("utf-8", errors="ignore")

    # Upload to GCS / Local Storage
    file_item.seek(0)
    gcs_uri, is_gcs = upload_to_gcs(file_item, destination_blob_name)

    # Trigger RAG service ingestion with team_id & content payload
    rag_status = "RAG Service Offline"
    candidate_urls = [
        config.RAG_SERVICE_URL,
        "https://rag-service-568333235349.europe-west3.run.app",
        "http://rag-service:5000",
        "http://host.docker.internal:8050",
        "http://172.17.0.1:8050",
        "http://localhost:8050"
    ]
    for rag_url in candidate_urls:
        if not rag_url:
            continue
        try:
            rag_res = requests.post(
                f"{rag_url}/ingest",
                json={
                    "team_id": team_id,
                    "filename": filename,
                    "content": file_content
                },
                timeout=10
            )
            if rag_res.ok:
                res_data = rag_res.json()
                chunks = res_data.get("chunks", 0)
                rag_status = f"RAG Indexing Complete ({chunks} chunks indexed for {team_id})"
                break
            else:
                rag_status = f"RAG Indexing Pending ({rag_res.status_code})"
        except Exception as e:
            logger.warning(f"RAG URL {rag_url} failed for {filename}: {e}")
            continue

    return {
        "file_id": file_id,
        "filename": filename,
        "team_id": team_id,
        "uploaded_by": user_id,
        "gcs_uri": gcs_uri,
        "is_cloud_gcs": is_gcs,
        "status": "UPLOADED",
        "rag_status": rag_status,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }


# ------------------------------------------------------------------
# File Upload Endpoint (Supports Multi-file & Parallel Ingestion)
# ------------------------------------------------------------------
@app.route("/upload", methods=["POST"])
def upload_file():
    uploaded_files = request.files.getlist("files") or request.files.getlist("file")
    if not uploaded_files and "file" in request.files:
        uploaded_files = [request.files["file"]]

    if not uploaded_files:
        return jsonify({"error": "No file provided in request"}), 400

    team_id = request.form.get("team_id", "team-alpha").strip()
    user_id = request.form.get("user_id", "admin").strip()

    # Process files in parallel using ThreadPoolExecutor
    results = []
    max_workers = min(8, len(uploaded_files))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(process_single_file, f, team_id, user_id) for f in uploaded_files if f and f.filename]
        for future in concurrent.futures.as_completed(futures):
            try:
                res = future.result()
                if res:
                    results.append(res)
            except Exception as e:
                logger.error(f"Error processing upload: {e}")

    if not results:
        return jsonify({"error": "No valid files were uploaded"}), 400

    # For single-file upload without 'files' parameter, maintain exact backwards compatibility
    if len(results) == 1 and "files" not in request.files:
        return jsonify(results[0]), 201

    return jsonify({
        "status": "BATCH_UPLOADED",
        "uploaded_count": len(results),
        "results": results,
        "team_id": team_id,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }), 201

# ------------------------------------------------------------------
# List Team Files
# ------------------------------------------------------------------
@app.route("/files/<team_id>", methods=["GET"])
def list_team_files(team_id):
    files = []
    team_dir = os.path.join(config.LOCAL_STORAGE_DIR, "teams", team_id, "files")
    if os.path.exists(team_dir):
        for fname in os.listdir(team_dir):
            fpath = os.path.join(team_dir, fname)
            if os.path.isfile(fpath):
                files.append({
                    "filename": fname,
                    "team_id": team_id,
                    "size_bytes": os.path.getsize(fpath),
                    "gcs_uri": f"gs://{config.GCS_BUCKET_NAME}/teams/{team_id}/files/{fname}"
                })
    return jsonify({"team_id": team_id, "files": files, "count": len(files)}), 200

# ------------------------------------------------------------------
# Delete Team File
# ------------------------------------------------------------------
@app.route("/files/<team_id>/<filename>", methods=["DELETE"])
def delete_file(team_id, filename):
    destination_blob_name = f"teams/{team_id}/files/{secure_filename(filename)}"
    success = delete_from_gcs(destination_blob_name)
    if success:
        return jsonify({"message": f"Successfully deleted {filename}", "team_id": team_id}), 200
    return jsonify({"error": f"File {filename} not found"}), 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5002))
    logger.info(f"Starting GCS Uploader Service on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=False)
