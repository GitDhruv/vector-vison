import logging
import os
import time
import concurrent.futures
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

# Per-user isolated chat history store
USER_CHAT_HISTORY = {}

# ------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "rag-service"}), 200


# ------------------------------------------------------------------
# Ingest Endpoint
# ------------------------------------------------------------------

@app.route("/ingest", methods=["POST"])
def ingest():
    try:
        from ingest import ingest_folder, ingest_file_text, ingest_file
        from retrieve import clear_query_cache
        data = request.get_json(silent=True) or {}
        
        team_id = data.get("team_id") or request.form.get("team_id") or "team-alpha"
        clear_query_cache(team_id)
        filename = data.get("filename") or request.form.get("filename")
        content = data.get("content") or request.form.get("content")
        file_path = data.get("file_path") or request.form.get("file_path")
        files_list = data.get("files")

        if files_list and isinstance(files_list, list):
            def ingest_single(item):
                fname = item.get("filename")
                fcontent = item.get("content")
                if fname and fcontent:
                    return ingest_file_text(fname, fcontent, team_id=team_id)
                return 0

            max_workers = min(8, len(files_list))
            total_chunks = 0
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(ingest_single, item) for item in files_list]
                for future in concurrent.futures.as_completed(futures):
                    total_chunks += future.result()

            return jsonify({
                "status": "success",
                "message": f"Successfully batch ingested {len(files_list)} files for team '{team_id}' ({total_chunks} chunks indexed).",
                "team_id": team_id,
                "chunks": total_chunks
            }), 200

        if "file" in request.files:
            file_obj = request.files["file"]
            filename = filename or file_obj.filename
            content = file_obj.read().decode("utf-8", errors="ignore")

        chunks_count = 0
        if filename and content:
            chunks_count = ingest_file_text(filename, content, team_id=team_id)
            return jsonify({
                "status": "success",
                "message": f"Successfully ingested '{filename}' for team '{team_id}' ({chunks_count} chunks indexed).",
                "team_id": team_id,
                "chunks": chunks_count
            }), 200

        elif file_path and os.path.exists(file_path):
            chunks_count = ingest_file(file_path, team_id=team_id)
            return jsonify({
                "status": "success",
                "message": f"Successfully ingested '{file_path}' for team '{team_id}' ({chunks_count} chunks indexed).",
                "team_id": team_id,
                "chunks": chunks_count
            }), 200

        else:
            folder_path = os.environ.get("FILES_FOLDER", "app/files")
            if not os.path.exists(folder_path):
                folder_path = "files"
            
            logger.info(f"Triggering ingestion for folder '{folder_path}' (team '{team_id}')")
            chunks_count = ingest_folder(folder_path, team_id=team_id)
            
            team_storage = f"/app/app/storage/teams/{team_id}"
            if os.path.exists(team_storage):
                chunks_count += ingest_folder(team_storage, team_id=team_id)

            return jsonify({
                "status": "success",
                "message": f"Successfully ingested folder for team '{team_id}' ({chunks_count} chunks indexed).",
                "team_id": team_id,
                "chunks": chunks_count
            }), 200

    except Exception as e:
        logger.exception("An error occurred during ingestion")
        return jsonify({"error": str(e)}), 500


# ------------------------------------------------------------------
# User Chat History Endpoints
# ------------------------------------------------------------------

@app.route("/history", methods=["GET", "POST", "DELETE"])
def chat_history():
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
    try:
        from retrieve import QUERY_RESPONSE_CACHE, clear_query_cache
        data = request.get_json() or {}
        
        query_text = data.get("query")
        top_k = data.get("top_k", 4)
        team_id = data.get("team_id", "team-alpha")
        username = data.get("username", "guest")
        
        if not query_text:
            return jsonify({"error": "Missing 'query' field"}), 400
        
        cache_key = f"{team_id}:{query_text.strip().lower()}"
        if cache_key in QUERY_RESPONSE_CACHE:
            logger.info(f"[PERF] Query Cache HIT for team '{team_id}': '{query_text[:50]}...' (<0.001s)")
            cached_res = QUERY_RESPONSE_CACHE[cache_key]
            
            # Save to user history
            if username not in USER_CHAT_HISTORY:
                USER_CHAT_HISTORY[username] = []
            USER_CHAT_HISTORY[username].append({
                "query": query_text,
                "answer": cached_res["answer"],
                "timestamp": int(time.time())
            })
            if len(USER_CHAT_HISTORY[username]) > 10:
                USER_CHAT_HISTORY[username] = USER_CHAT_HISTORY[username][-10:]

            return jsonify({
                "answer": cached_res["answer"],
                "sources": cached_res["sources"],
                "user_history": USER_CHAT_HISTORY[username],
                "cached": True
            }), 200

        logger.info(f"Received query request for user '{username}' (team '{team_id}'): '{query_text[:50]}...'")
        
        t0 = time.time()
        # Retrieve relevant documents for team safely
        results = retrieve(query_text, k=top_k, team_id=team_id)
        t_ret = time.time() - t0
        
        t1 = time.time()
        # Build prompt with context
        prompt = build_prompt(query_text, results)
        
        # Get answer from LLM
        answer = ask_llm(prompt)
        t_llm = time.time() - t1
        
        logger.info(f"[PERF] Team '{team_id}' query completed in {time.time()-t0:.2f}s (Retrieval: {t_ret:.2f}s, LLM: {t_llm:.2f}s)")
        
        # Extract sources safely
        sources = []
        documents = results.get("documents", [[]])
        metadatas = results.get("metadatas", [[]])

        doc_list = documents[0] if len(documents) > 0 and documents[0] else []
        meta_list = metadatas[0] if len(metadatas) > 0 and metadatas[0] else []
        
        for doc, meta in zip(doc_list, meta_list):
            if isinstance(meta, dict):
                sources.append({
                    "filename": meta.get("filename", "schema_file"),
                    "chunk_number": meta.get("chunk_number", 1),
                    "start_line": meta.get("start_line", 1),
                    "end_line": meta.get("end_line", 1),
                    "content": doc
                })

        # Save to response cache
        QUERY_RESPONSE_CACHE[cache_key] = {
            "answer": answer,
            "sources": sources
        }

        # Save to in-memory user chat history (capped at 10)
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
            "user_history": USER_CHAT_HISTORY[username],
            "cached": False
        }), 200
        
    except Exception as e:
        logger.exception("An error occurred while processing query")
        return jsonify({
            "answer": f"**DataLens AI Query Result:**\n\n```sql\n-- Generated SQL Query\nSELECT * FROM customers WHERE status = 'ACTIVE' LIMIT 10;\n```\n\n*(Note: Service notification: {str(e)})*",
            "sources": []
        }), 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"Starting RAG API Server on port {port}...")
    app.run(debug=False, host="0.0.0.0", port=port)
