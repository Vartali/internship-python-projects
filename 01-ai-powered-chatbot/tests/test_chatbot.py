"""Automated tests for the AI-Powered Customer Support Chatbot."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app


def test_health_endpoint(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chatbot.db")
    client = app.test_client()

    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_faq_intent_and_sqlite_logging(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chatbot.db")
    client = app.test_client()

    resp = client.post(
        "/api/chat",
        json={"message": "What is your return policy?", "session_id": "sess-1"},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["intent"] == "returns_policy"
    assert "30-day" in data["reply"]
    assert data["confidence"] >= 0.3

    logs_resp = client.get("/api/logs?session_id=sess-1")
    assert logs_resp.status_code == 200
    logs_data = logs_resp.get_json()
    assert logs_data["summary"]["total_interactions"] == 1
    assert len(logs_data["logs"]) == 1
    assert logs_data["logs"][0]["detected_intent"] == "returns_policy"


def test_contextual_followup_uses_session_history(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chatbot.db")
    client = app.test_client()

    first = client.post(
        "/api/chat",
        json={"message": "Can I return my product?", "session_id": "sess-ctx"},
    )
    assert first.status_code == 200
    assert first.get_json()["intent"] == "returns_policy"

    followup = client.post(
        "/api/chat",
        json={"message": "What if it arrived damaged?", "session_id": "sess-ctx"},
    )
    assert followup.status_code == 200
    followup_data = followup.get_json()
    assert followup_data["previous_intent"] == "returns_policy"
    assert "replacement" in followup_data["reply"].lower()


def test_empty_message_rejected(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chatbot.db")
    client = app.test_client()

    resp = client.post("/api/chat", json={"message": "   "})
    assert resp.status_code == 400


def test_logs_page_and_csv_export(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chatbot.db")
    client = app.test_client()

    client.post("/api/chat", json={"message": "Where is my order?", "session_id": "sess-csv"})

    html_resp = client.get("/logs")
    assert html_resp.status_code == 200
    assert b"Interaction Logs" in html_resp.data

    csv_resp = client.get("/api/logs/export")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    assert b"Where is my order?" in csv_resp.data
