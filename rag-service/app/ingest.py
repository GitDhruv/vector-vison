
import os
import uuid
from pathlib import Path

import logging

import chromadb
from chromadb.config import Settings
from openai import AzureOpenAI
from tqdm import tqdm

from config import config

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------

DATA_FOLDER = "data"
CHROMA_PATH = config.CHROMA_PATH
COLLECTION_NAME = "documents"

CHUNK_SIZE = 200
OVERLAP = 20

SUPPORTED_EXTENSIONS = {
    ".txt",
    ".java",
    ".py",
    ".js",
    ".ts",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".md",
    ".sql",
    ".properties",
    ".csv",
    ".log",
}

# ------------------------------------------------------------------
# Load Environment Variables
# ------------------------------------------------------------------

logger = logging.getLogger(__name__)

client = AzureOpenAI(
    azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
    api_key=config.AZURE_OPENAI_API_KEY,
    api_version=config.AZURE_OPENAI_API_VERSION,
)

EMBEDDING_MODEL = config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT

# ------------------------------------------------------------------
# Chroma DB
# ------------------------------------------------------------------

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = chroma_client.get_or_create_collection(
    name=COLLECTION_NAME
)

# ------------------------------------------------------------------
# Chunking
# ------------------------------------------------------------------


def chunk_file(file_path):
    """
    Returns list of chunks.
    """

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    chunks = []

    start = 0

    while start < len(lines):

        end = min(start + CHUNK_SIZE, len(lines))

        chunk = "".join(lines[start:end])

        chunks.append(
            {
                "text": chunk,
                "start_line": start + 1,
                "end_line": end,
            }
        )

        start += CHUNK_SIZE - OVERLAP

    return chunks


# ------------------------------------------------------------------
# Azure Embedding
# ------------------------------------------------------------------


def get_embedding(text):

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )

    return response.data[0].embedding


# ------------------------------------------------------------------
# Ingest Single File
# ------------------------------------------------------------------


def ingest_file(file_path):

    filename = Path(file_path).name

    chunks = chunk_file(file_path)

    logger.info(f"Processing {filename}")
    logger.info(f"Chunks : {len(chunks)}")

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for idx, chunk in enumerate(tqdm(chunks)):

        embedding = get_embedding(chunk["text"])

        ids.append(str(uuid.uuid4()))

        documents.append(chunk["text"])

        embeddings.append(embedding)

        metadatas.append(
            {
                "filename": filename,
                "chunk_number": idx,
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
            }
        )

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    logger.info(f"Stored {len(chunks)} chunks.")


# ------------------------------------------------------------------
# Walk Directory
# ------------------------------------------------------------------


def ingest_folder(folder):

    folder = Path(folder)

    files = []

    for ext in SUPPORTED_EXTENSIONS:
        files.extend(folder.rglob(f"*{ext}"))

    logger.info(f"Found {len(files)} files")

    for file in files:
        ingest_file(file)


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

if __name__ == "__main__":

    logger.info("Starting ingestion...")
    ingest_folder("./files")
    logger.info("Done!")