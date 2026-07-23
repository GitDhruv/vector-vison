import logging
import os
from flask import Flask, request, jsonify
from retrieve import retrieve, build_prompt, ask_llm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok"}), 200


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
        
        if not query_text:
            return jsonify({"error": "Missing 'query' field"}), 400
        
        logger.info(f"Received query request: '{query_text[:50]}...' with top_k={top_k}")
        
        # Retrieve relevant documents
        results = retrieve(query_text, k=top_k)
        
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

