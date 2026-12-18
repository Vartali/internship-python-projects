"""Flask web application for the AI-Powered Customer Support Chatbot."""

from __future__ import annotations

import os
import time
import uuid
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

from database import (
    DEFAULT_DB_PATH,
    export_logs_csv,
    get_analytics_summary,
    get_recent_logs,
    get_session_context,
    init_db,
    log_interaction,
)
from nlp_engine import ChatbotNLPEngine


def create_app(db_path: Path | str | None = None) -> Flask:
    """Application factory so tests can inject an isolated SQLite database."""
    app = Flask(__name__)
    resolved_db = Path(db_path) if db_path else DEFAULT_DB_PATH
    app.config["DB_PATH"] = resolved_db

    init_db(resolved_db)
    engine = ChatbotNLPEngine()

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/logs")
    def logs_page() -> str:
        logs = get_recent_logs(limit=100, db_path=resolved_db)
        summary = get_analytics_summary(db_path=resolved_db)
        return render_template("logs.html", logs=logs, summary=summary)

    @app.get("/api/health")
    def health() -> Response:
        return jsonify({"status": "ok", "service": "ai-powered-chatbot"})

    @app.post("/api/chat")
    def chat() -> tuple[Response, int] | Response:
        payload = request.get_json(silent=True) or {}
        user_message = str(payload.get("message", "")).strip()
        session_id = str(payload.get("session_id") or uuid.uuid4().hex[:12])

        if not user_message:
            return jsonify({"error": "Message cannot be empty."}), 400

        start = time.perf_counter()
        context = get_session_context(session_id=session_id, db_path=resolved_db)
        bot_result = engine.generate_reply(
            user_message=user_message,
            last_intent=context.get("last_intent"),
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        log_id = log_interaction(
            session_id=session_id,
            user_message=user_message,
            bot_response=bot_result.reply,
            detected_intent=bot_result.intent,
            confidence=bot_result.confidence,
            engine_used=bot_result.engine,
            response_time_ms=elapsed_ms,
            db_path=resolved_db,
        )

        return jsonify(
            {
                "log_id": log_id,
                "session_id": session_id,
                "reply": bot_result.reply,
                "intent": bot_result.intent,
                "confidence": round(bot_result.confidence, 3),
                "engine": bot_result.engine,
                "follow_up_hint": bot_result.follow_up_hint,
                "response_time_ms": round(elapsed_ms, 2),
                "previous_intent": context.get("last_intent"),
            }
        )

    @app.get("/api/logs")
    def api_logs() -> Response:
        session_id = request.args.get("session_id")
        limit = min(int(request.args.get("limit", 100)), 500)
        return jsonify(
            {
                "summary": get_analytics_summary(db_path=resolved_db),
                "logs": get_recent_logs(
                    limit=limit,
                    session_id=session_id,
                    db_path=resolved_db,
                ),
            }
        )

    @app.get("/api/logs/export")
    def api_logs_export() -> Response:
        csv_data = export_logs_csv(db_path=resolved_db)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=chatbot_interaction_logs.csv"},
        )

    return app


if __name__ == "__main__":
    flask_app = create_app()
    port = int(os.getenv("PORT", "5000"))
    flask_app.run(host="127.0.0.1", port=port, debug=False)
