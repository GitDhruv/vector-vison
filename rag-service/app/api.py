import logging
import os
import time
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

# Per-user isolated chat history store (capped at last 10 messages per user)
USER_CHAT_HISTORY = {}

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
# User Chat History Endpoints (Per-User Isolation & 10 Cap)
# ------------------------------------------------------------------

@app.route("/history", methods=["GET", "POST", "DELETE"])
def chat_history():
    """
    Manage isolated chat history per user (last 10 items)
    """
    try:
        if request.method == "GET":
            username = request.args.get("username", "guest")
            user_history = USER_CHAT_HISTORY.get(username, [])
            return jsonify({"username": username, "history": user_history}), 200

        elif request.method == "POST":
            data = request.get_json() or {}
            username = data.get("username", "guest")
            query = data.get("query")
            answer = data.get("answer")

            if not query or not answer:
                return jsonify({"error": "Missing 'query' or 'answer'"}), 400

            if username not in USER_CHAT_HISTORY:
                USER_CHAT_HISTORY[username] = []

            entry = {
                "query": query,
                "answer": answer,
                "timestamp": int(time.time())
            }

            USER_CHAT_HISTORY[username].append(entry)
            # Enforce strict 10 chat cap per user
            if len(USER_CHAT_HISTORY[username]) > 10:
                USER_CHAT_HISTORY[username] = USER_CHAT_HISTORY[username][-10:]

            return jsonify({
                "status": "success",
                "username": username,
                "history": USER_CHAT_HISTORY[username]
            }), 200

        elif request.method == "DELETE":
            username = request.args.get("username", "guest")
            USER_CHAT_HISTORY[username] = []
            return jsonify({"status": "cleared", "username": username}), 200

    except Exception as e:
        logger.exception("Error handling chat history")
        return jsonify({"error": str(e)}), 500


# ------------------------------------------------------------------
# Query Endpoint
# ------------------------------------------------------------------

@app.route("/query", methods=["POST"])
def query():
    """
    Retrieve answer to a query from RAG system and persist to user history
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        
        query_text = data.get("query")
        top_k = data.get("top_k", 10)
        team_id = data.get("team_id", "team-alpha")
        username = data.get("username", "guest")
        
        if not query_text:
            return jsonify({"error": "Missing 'query' field"}), 400
        
        logger.info(f"Received query request for user '{username}' (team '{team_id}'): '{query_text[:50]}...'")
        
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

        # Save to user chat history (capped at 10)
        if username not in USER_CHAT_HISTORY:
            USER_CHAT_HISTORY[username] = []

        USER_CHAT_HISTORY[username].append({
            "query": query_text,
            "answer": answer,
            "timestamp": int(time.time())
        })
        if len(USER_CHAT_HISTORY[username]) > 10:
            USER_CHAT_HISTORY[username] = USER_CHAT_HISTORY[username][-10:]
        
        return jsonify({
            "answer": answer,
            "sources": sources,
            "user_history": USER_CHAT_HISTORY[username]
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
