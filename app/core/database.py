"""Minimal SQLite persistence for recommendation history (standard library only)."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

_SCHEMA = """
CREATE TABLE IF NOT EXISTS recommendations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at   TEXT NOT NULL,
    provider     TEXT NOT NULL,
    profile_json TEXT NOT NULL,
    result_json  TEXT NOT NULL
);
"""


@contextmanager
def connect(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    """Open a connection, make sure the schema exists, commit on success."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(_SCHEMA)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_recommendation(
    db_path: str | Path, provider: str, profile: dict[str, Any], result: dict[str, Any]
) -> tuple[int, str]:
    """Store one recommendation and return its (id, created_at)."""
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO recommendations (created_at, provider, profile_json, result_json) "
            "VALUES (?, ?, ?, ?)",
            (
                created_at,
                provider,
                json.dumps(profile, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid), created_at


def list_recommendations(db_path: str | Path, limit: int = 10) -> list[dict[str, Any]]:
    """Return the most recent recommendations, newest first."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, created_at, provider, profile_json, result_json "
            "FROM recommendations ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "created_at": row["created_at"],
            "provider": row["provider"],
            "profile": json.loads(row["profile_json"]),
            "recommendation": json.loads(row["result_json"]),
        }
        for row in rows
    ]
