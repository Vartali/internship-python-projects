"""SQLite persistence layer for chatbot sessions and user interaction logs."""

from __future__ import annotations

import csv
import io
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "chatbot.db"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


@contextmanager
def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row dictionary access."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Create database tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                last_active TEXT NOT NULL,
                last_intent TEXT,
                turn_count INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS interaction_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_message TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                detected_intent TEXT NOT NULL,
                confidence REAL NOT NULL,
                engine_used TEXT NOT NULL,
                response_time_ms REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions (session_id)
            )
            """
        )


def get_session_context(session_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Return stored context for a session, or defaults if new."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT session_id, last_intent, turn_count, last_active FROM sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
    if row is None:
        return {"session_id": session_id, "last_intent": None, "turn_count": 0}
    return dict(row)


def upsert_session(
    session_id: str,
    last_intent: str | None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Create or update session state and increment turn count."""
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT turn_count FROM sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if existing is None:
            conn.execute(
                """
                INSERT INTO sessions (session_id, created_at, last_active, last_intent, turn_count)
                VALUES (?, ?, ?, ?, 1)
                """,
                (session_id, now, now, last_intent),
            )
        else:
            conn.execute(
                """
                UPDATE sessions
                SET last_active = ?, last_intent = ?, turn_count = turn_count + 1
                WHERE session_id = ?
                """,
                (now, last_intent, session_id),
            )


def log_interaction(
    session_id: str,
    user_message: str,
    bot_response: str,
    detected_intent: str,
    confidence: float,
    engine_used: str,
    response_time_ms: float,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Persist a single user-bot exchange and update session context."""
    now = _utc_now_iso()
    upsert_session(session_id=session_id, last_intent=detected_intent, db_path=db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO interaction_logs (
                session_id, user_message, bot_response,
                detected_intent, confidence, engine_used, response_time_ms, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                user_message,
                bot_response,
                detected_intent,
                round(float(confidence), 4),
                engine_used,
                round(float(response_time_ms), 2),
                now,
            ),
        )
        return int(cursor.lastrowid)


def get_recent_logs(
    limit: int = 100,
    session_id: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch recent interaction logs ordered newest-first."""
    with get_connection(db_path) as conn:
        if session_id:
            rows = conn.execute(
                """
                SELECT id, session_id, user_message, bot_response, detected_intent,
                       confidence, engine_used, response_time_ms, created_at
                FROM interaction_logs
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, session_id, user_message, bot_response, detected_intent,
                       confidence, engine_used, response_time_ms, created_at
                FROM interaction_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def get_analytics_summary(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Compute aggregate chatbot metrics from SQLite logs."""
    with get_connection(db_path) as conn:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS total_interactions,
                COUNT(DISTINCT session_id) AS total_sessions,
                COALESCE(AVG(confidence), 0.0) AS avg_confidence,
                COALESCE(AVG(response_time_ms), 0.0) AS avg_response_time_ms
            FROM interaction_logs
            """
        ).fetchone()
        intent_rows = conn.execute(
            """
            SELECT detected_intent, COUNT(*) AS count
            FROM interaction_logs
            GROUP BY detected_intent
            ORDER BY count DESC
            LIMIT 8
            """
        ).fetchall()

    return {
        "total_interactions": int(totals["total_interactions"]),
        "total_sessions": int(totals["total_sessions"]),
        "avg_confidence": round(float(totals["avg_confidence"]), 3),
        "avg_response_time_ms": round(float(totals["avg_response_time_ms"]), 2),
        "top_intents": [dict(r) for r in intent_rows],
    }


def export_logs_csv(db_path: Path | str = DEFAULT_DB_PATH) -> str:
    """Return all interaction logs formatted as a CSV string."""
    logs = get_recent_logs(limit=10000, db_path=db_path)
    output = io.StringIO()
    fieldnames = [
        "id",
        "session_id",
        "user_message",
        "bot_response",
        "detected_intent",
        "confidence",
        "engine_used",
        "response_time_ms",
        "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(logs)
    return output.getvalue()
