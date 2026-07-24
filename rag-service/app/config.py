import os
import logging
import functools
from dotenv import load_dotenv

load_dotenv()

@functools.lru_cache(maxsize=16)
def get_secret(secret_id, version_id="latest"):
    """
    Fetch secret from Google Secret Manager.
    Expects GCP_PROJECT_ID environment variable.
    """
    project_id = os.environ.get("GCP_PROJECT_ID")
    if not project_id:
        logging.warning("GCP_PROJECT_ID not set, falling back to environment variable for secret.")
        return os.environ.get(secret_id)
        
    try:
        from google.cloud import secretmanager
        client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
        response = client.access_secret_version(request={"name": name})
        payload = response.payload.data.decode("UTF-8")
        return payload
    except Exception as e:
        logging.error(f"Failed to fetch secret {secret_id} from Secret Manager: {e}")
        logging.info("Falling back to environment variable.")
        return os.environ.get(secret_id)

class Config:
    AZURE_OPENAI_ENDPOINT = os.environ.get("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION")
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT = os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
    AZURE_OPENAI_CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT")
    CHROMA_PATH = os.environ.get("CHROMA_PATH", "chroma_db")
    
    @property
    def AZURE_OPENAI_API_KEY(self):
        # Allow overriding the secret name using an env variable, otherwise default to the key name
        secret_name = os.environ.get("AZURE_OPENAI_API_KEY_SECRET_NAME", "AZURE_OPENAI_API_KEY")
        return get_secret(secret_name)


config = Config()
