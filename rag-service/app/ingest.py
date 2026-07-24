import os
import uuid
import concurrent.futures
from pathlib import Path
import logging
import chromadb
from openai import AzureOpenAI
from config import config

logger = logging.getLogger(__name__)

DATA_FOLDER = "data"
CHROMA_PATH = config.CHROMA_PATH
COLLECTION_NAME = "documents"

CHUNK_SIZE = 200
OVERLAP = 20

SUPPORTED_EXTENSIONS = {
    ".txt", ".java", ".py", ".js", ".ts", ".json", ".xml",
    ".yaml", ".yml", ".md", ".sql", ".properties", ".csv", ".log", ".pdf"
}

try:
    client = AzureOpenAI(
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
        api_version=config.AZURE_OPENAI_API_VERSION,
    )
except Exception as e:
    logger.error(f"Failed to initialize AzureOpenAI client in ingest: {e}")
    client = None

EMBEDDING_MODEL = config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
default_collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)

def get_team_collection(team_id: str):
    if not team_id:
        return default_collection
    col_name = f"team_{team_id.replace('-', '_')}"
    return chroma_client.get_or_create_collection(name=col_name)

def get_embedding(text):
    if not client:
        return [0.0] * 1536
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding

def chunk_text(text_content):
    lines = text_content.splitlines(keepends=True)
    if not lines:
        return []
    chunks = []
    start = 0
    while start < len(lines):
        end = min(start + CHUNK_SIZE, len(lines))
        chunk_str = "".join(lines[start:end])
        chunks.append({
            "text": chunk_str,
            "start_line": start + 1,
            "end_line": end,
        })
        start += CHUNK_SIZE - OVERLAP
    return chunks

def ingest_file_text(filename, text_content, team_id="team-alpha"):
    chunks = chunk_text(text_content)
    if not chunks:
        logger.warning(f"No content to chunk for file: {filename}")
        return 0

    logger.info(f"Ingesting file '{filename}' for team '{team_id}' ({len(chunks)} chunks in parallel)...")

    # Generate embeddings in parallel
    def process_chunk(idx_chunk):
        idx, chunk = idx_chunk
        emb = get_embedding(chunk["text"])
        return idx, chunk, emb

    chunk_tuples = list(enumerate(chunks))
    max_workers = min(8, len(chunks))
    processed_results = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(process_chunk, item) for item in chunk_tuples]
        for future in concurrent.futures.as_completed(futures):
            processed_results.append(future.result())

    # Sort back by chunk index
    processed_results.sort(key=lambda x: x[0])

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for idx, chunk, embedding in processed_results:
        ids.append(str(uuid.uuid4()))
        documents.append(chunk["text"])
        embeddings.append(embedding)
        metadatas.append({
            "filename": filename,
            "team_id": team_id,
            "chunk_number": idx,
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
        })

    # Add to team-specific collection
    team_col = get_team_collection(team_id)
    team_col.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)

    # Only add to default collection if team_id is missing or default
    if not team_id or team_id in ["default", "team-alpha"]:
        default_collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)

    logger.info(f"Successfully stored {len(chunks)} chunks in ChromaDB for team '{team_id}'.")
    return len(chunks)

def ingest_file(file_path, team_id="team-alpha"):
    filename = Path(file_path).name
    try:
        if str(file_path).lower().endswith(".pdf"):
            import pypdf
            reader = pypdf.PdfReader(file_path)
            content = "\n".join([page.extract_text() or "" for page in reader.pages])
            logger.info(f"Extracted {len(content)} chars from PDF file '{filename}'")
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        return ingest_file_text(filename, content, team_id=team_id)
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {e}")
        return 0

def ingest_folder(folder, team_id="team-alpha"):
    folder = Path(folder)
    if not folder.exists():
        logger.warning(f"Folder path does not exist: {folder}")
        return 0

    files = []
    for ext in SUPPORTED_EXTENSIONS:
        files.extend(folder.rglob(f"*{ext}"))

    logger.info(f"Found {len(files)} files in {folder} for team '{team_id}'")
    total_chunks = 0
    for file in files:
        total_chunks += ingest_file(file, team_id=team_id)

    return total_chunks

if __name__ == "__main__":
    logger.info("Starting initial ingestion...")
    ingest_folder("./files")
    logger.info("Done!")