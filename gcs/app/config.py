import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    GCS_BUCKET_NAME = os.environ.get("GCS_BUCKET_NAME", "querycraft-datalens-storage")
    GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID")
    RAG_SERVICE_URL = os.environ.get("RAG_SERVICE_URL", "http://localhost:8050")
    LOCAL_STORAGE_DIR = os.environ.get("LOCAL_STORAGE_DIR", os.path.join(os.path.dirname(__file__), "storage"))

config = Config()
