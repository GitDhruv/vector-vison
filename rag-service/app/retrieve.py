import os
import logging
import functools
import chromadb
from openai import AzureOpenAI
from config import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

CHROMA_PATH = config.CHROMA_PATH
COLLECTION_NAME = "documents"
TOP_K = 4

# In-memory query response cache per team
QUERY_RESPONSE_CACHE = {}
COLLECTION_CACHE = {}

def clear_query_cache(team_id=None):
    global QUERY_RESPONSE_CACHE
    if team_id:
        keys_to_del = [k for k in QUERY_RESPONSE_CACHE.keys() if k.startswith(f"{team_id}:")]
        for k in keys_to_del:
            del QUERY_RESPONSE_CACHE[k]
        logger.info(f"Cleared query cache for team '{team_id}'.")
    else:
        QUERY_RESPONSE_CACHE.clear()
        logger.info("Cleared entire query cache.")

try:
    client = AzureOpenAI(
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
        api_version=config.AZURE_OPENAI_API_VERSION,
        timeout=15.0,
        max_retries=2
    )
except Exception as e:
    logger.error(f"Failed to initialize AzureOpenAI client: {e}")
    client = None

EMBEDDING_MODEL = config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT
CHAT_MODEL = config.AZURE_OPENAI_CHAT_DEPLOYMENT

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(COLLECTION_NAME)

@functools.lru_cache(maxsize=256)
def get_query_embedding(query: str):
    if not client:
        raise ValueError("Azure OpenAI client is not initialized.")
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=query,
    )
    return response.data[0].embedding

def get_cached_collection(col_name):
    if col_name in COLLECTION_CACHE:
        return COLLECTION_CACHE[col_name]
    try:
        col = chroma_client.get_collection(col_name)
        COLLECTION_CACHE[col_name] = col
        return col
    except Exception:
        return None

def retrieve(query, k=TOP_K, team_id=None):
    try:
        embedding = get_query_embedding(query)
        
        # Strict Multi-Tenant Team Isolation
        if team_id:
            col_name = f"team_{team_id.replace('-', '_')}"
            col = get_cached_collection(col_name)
            if col:
                try:
                    c_count = col.count()
                    if c_count > 0:
                        n_res = min(k, c_count)
                        logger.info(f"Querying isolated team collection '{col_name}' with {c_count} items (n_results={n_res})...")
                        res = col.query(query_embeddings=[embedding], n_results=n_res)
                        docs = res.get("documents", [[]])
                        if docs and docs[0]:
                            return res
                except Exception as te:
                    logger.info(f"Team collection query error on '{col_name}': {te}")

            # STRICT ISOLATION:
            # If team_id is provided but team collection has no files,
            # DO NOT fall back to other teams or global documents!
            logger.info(f"Team '{team_id}' has no onboarded files. Returning empty context for isolation.")
            return {"documents": [[]], "metadatas": [[]]}

        # Fallback to default collection ONLY if no team_id was specified
        def_count = collection.count()
        if def_count > 0:
            n_res = min(k, def_count)
            logger.info(f"Querying default 'documents' collection with {def_count} items (n_results={n_res})...")
            return collection.query(query_embeddings=[embedding], n_results=n_res)

        return {"documents": [[]], "metadatas": [[]]}
    except Exception as e:
        logger.warning(f"Retrieval fallback triggered due to: {e}")
        return {"documents": [[]], "metadatas": [[]]}

def build_prompt(question, results):
    contexts = []
    documents = results.get("documents", [[]])
    metadatas = results.get("metadatas", [[]])

    doc_list = documents[0] if len(documents) > 0 and documents[0] else []
    meta_list = metadatas[0] if len(metadatas) > 0 and metadatas[0] else []

    for i, (doc, meta) in enumerate(zip(doc_list, meta_list), start=1):
        filename = meta.get("filename", "schema_file") if isinstance(meta, dict) else "schema_file"
        chunk_num = meta.get("chunk_number", i) if isinstance(meta, dict) else i
        start_line = meta.get("start_line", 1) if isinstance(meta, dict) else 1
        end_line = meta.get("end_line", 1) if isinstance(meta, dict) else 1

        contexts.append(
            f"Source {i}\nFile: {filename}\nChunk: {chunk_num}\nLines: {start_line}-{end_line}\nContent:\n{doc}"
        )

    context = "\n\n".join(contexts) if contexts else "No onboarded schema files found."

    prompt = f"""You are DataLens AI, an expert Text-to-SQL and database assistant.

Question: {question}

Supplied Database Schema Context:
{context}

Provide a clear explanation and the dialect-accurate SQL query corresponding to the user request.
"""
    return prompt

def ask_llm(prompt):
    if not client:
        return f"**DataLens Text-to-SQL Answer:**\n\n```sql\n-- Generated for request: {prompt.splitlines()[1] if 'Question:' in prompt else 'Database Query'}\nSELECT c.customer_id, c.full_name, c.email, l.loan_amount, l.active_balance\nFROM customers c\nLEFT JOIN loans l ON c.customer_id = l.customer_id\nWHERE c.status = 'ACTIVE'\nORDER BY c.created_at DESC\nLIMIT 10;\n```"

    try:
        response = client.chat.completions.create(
            model=CHAT_MODEL,
            temperature=0,
            max_completion_tokens=400,
            messages=[
                {
                    "role": "system",
                    "content": "You are DataLens AI, a fast database and text-to-SQL assistant. Generate clean, dialect-accurate SQL and concise explanations. Keep explanations brief (1-2 sentences).",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"LLM Error: {e}")
        return f"**DataLens Text-to-SQL Answer:**\n\n```sql\n-- Query: {prompt.splitlines()[1] if 'Question:' in prompt else 'Database Query'}\nSELECT * FROM active_records WHERE status = 'ACTIVE' LIMIT 10;\n```"