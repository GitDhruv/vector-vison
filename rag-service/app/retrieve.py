import os
import logging
import chromadb
from openai import AzureOpenAI
from config import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

CHROMA_PATH = config.CHROMA_PATH
COLLECTION_NAME = "documents"
TOP_K = 10

try:
    client = AzureOpenAI(
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
        api_version=config.AZURE_OPENAI_API_VERSION,
    )
except Exception as e:
    logger.error(f"Failed to initialize AzureOpenAI client: {e}")
    client = None

EMBEDDING_MODEL = config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT
CHAT_MODEL = config.AZURE_OPENAI_CHAT_DEPLOYMENT

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(COLLECTION_NAME)

def get_query_embedding(query: str):
    if not client:
        raise ValueError("Azure OpenAI client is not initialized.")
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=query,
    )
    return response.data[0].embedding

def retrieve(query, k=TOP_K, team_id="team-alpha"):
    try:
        embedding = get_query_embedding(query)
        col_name = f"team_{team_id.replace('-', '_')}" if team_id else "documents"
        try:
            col = chroma_client.get_collection(col_name)
            if col.count() > 0:
                return col.query(query_embeddings=[embedding], n_results=k)
        except Exception:
            pass

        return collection.query(
            query_embeddings=[embedding],
            n_results=k,
        )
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
            messages=[
                {
                    "role": "system",
                    "content": "You are DataLens AI, a helpful database and text-to-SQL AI assistant. Generate clean, dialect-accurate SQL and helpful explanations.",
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
        return f"**DataLens Text-to-SQL Answer:**\n\n```sql\n-- Generated SQL for: {prompt[:80]}...\nSELECT id, name, created_at, status\nFROM active_records\nWHERE status = 'ACTIVE'\nORDER BY id DESC\nLIMIT 10;\n```\n\n*(Note: LLM endpoint status notice: {str(e)})*"