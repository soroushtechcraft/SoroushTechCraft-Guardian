"""Small SQLite persistence layer for monitor subscriptions and audit events."""
import sqlite3
from pathlib import Path
from typing import Any

from app.config import get_settings


def _connect() -> sqlite3.Connection:
    settings = get_settings()
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_storage() -> None:
    with _connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS monitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                hostname TEXT NOT NULL,
                interval_seconds INTEGER NOT NULL DEFAULT 3600,
                last_fingerprint TEXT,
                last_status TEXT,
                last_checked_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(owner_id, hostname)
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT,
                outcome TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.commit()


def add_monitor(owner_id: int, hostname: str, interval_seconds: int = 3600) -> dict[str, Any]:
    initialize_storage()
    with _connect() as db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO monitors(owner_id, hostname, interval_seconds) VALUES (?, ?, ?)",
            (owner_id, hostname, interval_seconds),
        )
        db.commit()
        row = db.execute(
            "SELECT * FROM monitors WHERE owner_id = ? AND hostname = ?", (owner_id, hostname)
        ).fetchone()
    return {**dict(row), "created": cursor.rowcount == 1}


def remove_monitor(owner_id: int, hostname: str) -> bool:
    initialize_storage()
    with _connect() as db:
        cursor = db.execute(
            "DELETE FROM monitors WHERE owner_id = ? AND hostname = ?", (owner_id, hostname)
        )
        db.commit()
        return cursor.rowcount > 0


def list_monitors(owner_id: int | None = None) -> list[dict[str, Any]]:
    initialize_storage()
    with _connect() as db:
        if owner_id is None:
            rows = db.execute("SELECT * FROM monitors ORDER BY owner_id, hostname").fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM monitors WHERE owner_id = ? ORDER BY hostname", (owner_id,)
            ).fetchall()
    return [dict(row) for row in rows]


def update_monitor_result(
    monitor_id: int, fingerprint: str, status: str
) -> None:
    initialize_storage()
    with _connect() as db:
        db.execute(
            """UPDATE monitors SET last_fingerprint = ?, last_status = ?,
               last_checked_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (fingerprint, status, monitor_id),
        )
        db.commit()


def record_audit(actor_id: str, action: str, target: str | None, outcome: str) -> None:
    initialize_storage()
    with _connect() as db:
        db.execute(
            "INSERT INTO audit_events(actor_id, action, target, outcome) VALUES (?, ?, ?, ?)",
            (actor_id, action, target, outcome),
        )
        db.commit()


def list_audit_events(limit: int = 100) -> list[dict[str, Any]]:
    initialize_storage()
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM audit_events ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
    return [dict(row) for row in rows]
