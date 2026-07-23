import logging
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from retrieve import retrieve, build_prompt, ask_llm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok"}), 200


# ------------------------------------------------------------------
# Ingest Endpoint
# ------------------------------------------------------------------

@app.route("/ingest", methods=["POST"])
def ingest():
    """
    Ingest documents from app/files into ChromaDB
    """
    try:
        from ingest import ingest_folder
        folder_path = os.environ.get("FILES_FOLDER", "app/files")
        if not os.path.exists(folder_path):
            folder_path = "files"
        
        logger.info(f"Triggering ingestion for folder: {folder_path}")
        ingest_folder(folder_path)
        return jsonify({"status": "success", "message": f"Successfully ingested documents from {folder_path}"}), 200
    except Exception as e:
        logger.exception("An error occurred during ingestion")
        return jsonify({"error": str(e)}), 500



# ------------------------------------------------------------------
# Query Endpoint
# ------------------------------------------------------------------

@app.route("/query", methods=["POST"])
def query():
    """
    Retrieve answer to a query from RAG system
    
    Request body:
    {
        "query": "your question here",
        "top_k": 10  # optional, default is 10
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        
        query_text = data.get("query")
        top_k = data.get("top_k", 10)
        team_id = data.get("team_id", "team-alpha")
        
        if not query_text:
            return jsonify({"error": "Missing 'query' field"}), 400
        
        logger.info(f"Received query request for team '{team_id}': '{query_text[:50]}...' with top_k={top_k}")
        
        # Retrieve relevant documents for team
        results = retrieve(query_text, k=top_k, team_id=team_id)
        
        # Build prompt with context
        prompt = build_prompt(query_text, results)
        
        # Get answer from LLM
        answer = ask_llm(prompt)
        
        # Extract sources
        sources = []
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        
        for doc, meta in zip(documents, metadatas):
            sources.append({
                "filename": meta["filename"],
                "chunk_number": meta["chunk_number"],
                "start_line": meta["start_line"],
                "end_line": meta["end_line"],
                "content": doc
            })
        
        return jsonify({
            "answer": answer,
            "sources": sources
        }), 200
        
    except Exception as e:
        logger.exception("An error occurred while processing query")
        return jsonify({"error": str(e)}), 500


# ------------------------------------------------------------------
# Error Handlers
# ------------------------------------------------------------------

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"Starting RAG API Server on port {port}...")
    app.run(debug=False, host="0.0.0.0", port=port)

