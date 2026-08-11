from __future__ import annotations

import math
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .models import AddRequest, SearchItem


TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u3400-\u4dbf\u4e00-\u9fff]")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def db_path() -> str:
    value = os.getenv("MEMORY_DB_PATH", "./data/memory.db")
    path = Path(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                message_index INTEGER NOT NULL,
                role TEXT NOT NULL,
                source_timestamp TEXT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(request_id, message_index)
            );

            CREATE INDEX IF NOT EXISTS idx_memories_user
                ON memories(user_id);

            CREATE INDEX IF NOT EXISTS idx_memories_user_created
                ON memories(user_id, created_at DESC);

            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
            USING fts5(
                content,
                content='memories',
                content_rowid='rowid',
                tokenize='unicode61'
            );

            CREATE TRIGGER IF NOT EXISTS memories_ai
            AFTER INSERT ON memories
            BEGIN
                INSERT INTO memories_fts(rowid, content)
                VALUES (new.rowid, new.content);
            END;

            CREATE TRIGGER IF NOT EXISTS memories_ad
            AFTER DELETE ON memories
            BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, content)
                VALUES ('delete', old.rowid, old.content);
            END;

            CREATE TRIGGER IF NOT EXISTS memories_au
            AFTER UPDATE ON memories
            BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, content)
                VALUES ('delete', old.rowid, old.content);
                INSERT INTO memories_fts(rowid, content)
                VALUES (new.rowid, new.content);
            END;
            """
        )


def _timestamp_to_text(value) -> str | None:
    if value is None:
        return None
    return str(value)


def add_memories(req: AddRequest) -> None:
    created_at = utc_now_iso()
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for idx, message in enumerate(req.messages):
            conn.execute(
                """
                INSERT OR IGNORE INTO memories (
                    id, user_id, session_id, request_id, message_index,
                    role, source_timestamp, content, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"mem_{uuid.uuid4().hex}",
                    req.user_id,
                    req.session_id,
                    req.request_id,
                    idx,
                    message.role,
                    _timestamp_to_text(message.timestamp),
                    message.content,
                    created_at,
                ),
            )
        conn.commit()


def _extract_terms(text: str) -> list[str]:
    # Keep the query safe for FTS5. Alphanumeric terms and individual CJK
    # characters work with the default unicode61 tokenizer and avoid exposing
    # raw user syntax to the MATCH expression.
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]


def _fts_query(text: str) -> str | None:
    terms = _extract_terms(text)
    if not terms:
        return None

    # Deduplicate while preserving order and limit expression size.
    seen = set()
    unique = []
    for term in terms:
        if term not in seen:
            seen.add(term)
            unique.append(term)
        if len(unique) >= 64:
            break

    escaped = [term.replace('"', '""') for term in unique]
    return " OR ".join(f'"{term}"' for term in escaped)


def _fallback_recent(user_id: str, limit: int) -> list[SearchItem]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, content, created_at
            FROM memories
            WHERE user_id = ?
            ORDER BY created_at DESC, rowid DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()

    return [
        SearchItem(
            id=row["id"],
            content=row["content"],
            score=1.0 / (rank + 1),
            created_at=row["created_at"],
        )
        for rank, row in enumerate(rows)
    ]


def search_memories(
    user_id: str,
    query: str,
    options: list[str] | None,
    top_k: int,
) -> list[SearchItem]:
    limit = max(1, min(int(top_k), 100))

    retrieval_text = query
    if options:
        retrieval_text += "\n" + "\n".join(options)

    match_expr = _fts_query(retrieval_text)
    if not match_expr:
        return _fallback_recent(user_id, limit)

    with connect() as conn:
        rows = conn.execute(
            """
            SELECT
                m.id,
                m.content,
                m.created_at,
                bm25(memories_fts) AS bm25_score
            FROM memories_fts
            JOIN memories AS m
              ON m.rowid = memories_fts.rowid
            WHERE memories_fts MATCH ?
              AND m.user_id = ?
            ORDER BY bm25_score ASC, m.created_at DESC
            LIMIT ?
            """,
            (match_expr, user_id, limit),
        ).fetchall()

    if not rows:
        return _fallback_recent(user_id, limit)

    # SQLite FTS5 BM25 is ordered with smaller values being better and often
    # returns negative values. We expose a simple monotonic positive score.
    items: list[SearchItem] = []
    for rank, row in enumerate(rows):
        raw = float(row["bm25_score"])
        strength = abs(raw)
        score = strength / (1.0 + strength)
        # Ensure deterministic rank separation even when scores are tiny.
        score = max(score, 1.0 / (rank + 2))
        items.append(
            SearchItem(
                id=row["id"],
                content=row["content"],
                score=round(score, 6),
                created_at=row["created_at"],
            )
        )
    return items
