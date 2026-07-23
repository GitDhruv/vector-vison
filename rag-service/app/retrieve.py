
import os

import logging

import chromadb
from openai import AzureOpenAI

from config import config

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------

CHROMA_PATH = config.CHROMA_PATH
COLLECTION_NAME = "documents"

TOP_K = 10

# ------------------------------------------------------------------
# Load Environment Variables
# ------------------------------------------------------------------

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

client = AzureOpenAI(
    azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
    api_key=config.AZURE_OPENAI_API_KEY,
    api_version=config.AZURE_OPENAI_API_VERSION,
)

EMBEDDING_MODEL = config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT
CHAT_MODEL = config.AZURE_OPENAI_CHAT_DEPLOYMENT

# ------------------------------------------------------------------
# ChromaDB
# ------------------------------------------------------------------

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = chroma_client.get_or_create_collection(COLLECTION_NAME)

# ------------------------------------------------------------------
# Embedding
# ------------------------------------------------------------------


def get_query_embedding(query: str):

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=query,
    )

    return response.data[0].embedding


# ------------------------------------------------------------------
# Retrieve Top-K
# ------------------------------------------------------------------


def retrieve(query, k=TOP_K, team_id="team-alpha"):
    embedding = get_query_embedding(query)
    
    # Attempt to retrieve from team-specific collection
    col_name = f"team_{team_id.replace('-', '_')}" if team_id else "documents"
    try:
        col = chroma_client.get_collection(col_name)
        if col.count() > 0:
            return col.query(query_embeddings=[embedding], n_results=k)
    except Exception:
        pass

    # Fallback to primary default collection
    return collection.query(
        query_embeddings=[embedding],
        n_results=k,
    )


# ------------------------------------------------------------------
# Build Prompt
# ------------------------------------------------------------------


def build_prompt(question, results):

    contexts = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    for i, (doc, meta) in enumerate(zip(documents, metadatas), start=1):

        contexts.append(
            f"""
Source {i}

File: {meta["filename"]}

Chunk: {meta["chunk_number"]}

Lines: {meta["start_line"]}-{meta["end_line"]}

Content:
{doc}
"""
        )

    context = "\n\n".join(contexts)

    prompt = f"""
You are a helpful AI assistant.

Answer ONLY using the supplied context.

If the answer cannot be found in the context,
reply:

"I couldn't find this information in the provided documents."

-----------------------
Context

{context}

-----------------------

Question

{question}

Answer:
"""

    return prompt


# ------------------------------------------------------------------
# Azure Chat
# ------------------------------------------------------------------


def ask_llm(prompt):

    response = client.chat.completions.create(
        model=CHAT_MODEL,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": (
                    "You answer only from the supplied context. "
                    "Do not hallucinate."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    )

    return response.choices[0].message.content


# ------------------------------------------------------------------
# Pretty Print Sources
# ------------------------------------------------------------------


def print_sources(results):

    print("\n================ SOURCES ================\n")

    metas = results["metadatas"][0]

    for i, meta in enumerate(metas, start=1):

        print(
            f"{i}. {meta['filename']} | "
            f"Chunk {meta['chunk_number']} | "
            f"Lines {meta['start_line']}-{meta['end_line']}"
        )

    print()


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------


def main():

    print("\nLocal RAG Chat")
    print("Type 'exit' to quit.\n")

    while True:

        question = input("Question: ")

        if question.lower() in {"exit", "quit"}:
            break

        results = retrieve(question)

        prompt = build_prompt(question, results)

        answer = ask_llm(prompt)

        print("\n================ ANSWER ================\n")

        print(answer)

        print_sources(results)


if __name__ == "__main__":
    main()