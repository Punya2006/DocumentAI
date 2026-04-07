from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .models import ChatSessionSummary, IndexedDocumentRecord, SourceCitation


class DatabaseClient:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    file_hash TEXT PRIMARY KEY,
                    source_name TEXT NOT NULL,
                    source_path TEXT NOT NULL UNIQUE,
                    uploaded_at TEXT NOT NULL,
                    indexed_at TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_session_created_at
                ON messages (session_id, created_at);
                """
            )

    def get_document_by_hash(self, file_hash: str) -> sqlite3.Row | None:
        with self._connect() as connection:
            return connection.execute(
                "SELECT * FROM documents WHERE file_hash = ?",
                (file_hash,),
            ).fetchone()

    def get_document_by_path(self, source_path: str) -> sqlite3.Row | None:
        with self._connect() as connection:
            return connection.execute(
                "SELECT * FROM documents WHERE source_path = ?",
                (source_path,),
            ).fetchone()

    def upsert_document(self, record: IndexedDocumentRecord) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    file_hash,
                    source_name,
                    source_path,
                    uploaded_at,
                    indexed_at,
                    chunk_count
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(file_hash) DO UPDATE SET
                    source_name = excluded.source_name,
                    source_path = excluded.source_path,
                    uploaded_at = excluded.uploaded_at,
                    indexed_at = excluded.indexed_at,
                    chunk_count = excluded.chunk_count
                """,
                (
                    record.file_hash,
                    record.source_name,
                    record.source_path,
                    record.uploaded_at,
                    record.indexed_at,
                    record.chunk_count,
                ),
            )

    def delete_document(self, file_hash: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM documents WHERE file_hash = ?",
                (file_hash,),
            )

    def list_documents(self, limit: int = 50) -> list[IndexedDocumentRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT source_name, source_path, file_hash, uploaded_at, indexed_at, chunk_count
                FROM documents
                ORDER BY indexed_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            IndexedDocumentRecord(
                source_name=row["source_name"],
                source_path=row["source_path"],
                file_hash=row["file_hash"],
                uploaded_at=row["uploaded_at"],
                indexed_at=row["indexed_at"],
                chunk_count=row["chunk_count"],
            )
            for row in rows
        ]

    def get_document_stats(self) -> dict[str, int]:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS document_count, COALESCE(SUM(chunk_count), 0) AS chunk_count
                FROM documents
                """
            ).fetchone()
            sessions = connection.execute("SELECT COUNT(*) AS session_count FROM sessions").fetchone()

        return {
            "document_count": int(row["document_count"]),
            "chunk_count": int(row["chunk_count"]),
            "session_count": int(sessions["session_count"]),
        }

    def create_session(self, title: str = "New session", session_id: str | None = None, created_at: str = "") -> str:
        session_id = session_id or str(uuid.uuid4())
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO sessions (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, title, created_at, created_at),
            )
        return session_id

    def session_exists(self, session_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
        return row is not None

    def touch_session(self, session_id: str, updated_at: str, title_hint: str | None = None) -> None:
        with self._connect() as connection:
            current = connection.execute(
                "SELECT title FROM sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
            if current is None:
                connection.execute(
                    """
                    INSERT INTO sessions (id, title, created_at, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (session_id, title_hint or "New session", updated_at, updated_at),
                )
                return

            title = current["title"]
            if title_hint and title in {"New session", "Untitled session"}:
                title = title_hint

            connection.execute(
                "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
                (title, updated_at, session_id),
            )

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        sources: list[SourceCitation] | None,
        created_at: str,
        message_id: str | None = None,
    ) -> str:
        message_id = message_id or str(uuid.uuid4())
        sources_json = json.dumps([source.to_dict() for source in sources or []])
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO messages (id, session_id, role, content, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, session_id, role, content, sources_json, created_at),
            )
        return message_id

    def get_session_messages(self, session_id: str) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, role, content, sources_json, created_at
                FROM messages
                WHERE session_id = ?
                ORDER BY created_at ASC
                """,
                (session_id,),
            ).fetchall()

        messages: list[dict[str, object]] = []
        for row in rows:
            raw_sources = json.loads(row["sources_json"] or "[]")
            messages.append(
                {
                    "id": row["id"],
                    "role": row["role"],
                    "content": row["content"],
                    "sources": raw_sources,
                    "created_at": row["created_at"],
                }
            )
        return messages

    def get_recent_messages(self, session_id: str, limit: int = 6) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, role, content, sources_json, created_at
                FROM messages
                WHERE session_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()

        messages = []
        for row in reversed(rows):
            messages.append(
                {
                    "id": row["id"],
                    "role": row["role"],
                    "content": row["content"],
                    "sources": json.loads(row["sources_json"] or "[]"),
                    "created_at": row["created_at"],
                }
            )
        return messages

    def list_sessions(self, limit: int = 50) -> list[ChatSessionSummary]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    s.id,
                    s.title,
                    s.created_at,
                    s.updated_at,
                    COALESCE(COUNT(m.id), 0) AS message_count,
                    COALESCE((
                        SELECT content
                        FROM messages
                        WHERE session_id = s.id
                        ORDER BY created_at DESC
                        LIMIT 1
                    ), '') AS preview
                FROM sessions s
                LEFT JOIN messages m ON m.session_id = s.id
                GROUP BY s.id, s.title, s.created_at, s.updated_at
                ORDER BY s.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            ChatSessionSummary(
                session_id=row["id"],
                title=row["title"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                preview=row["preview"],
                message_count=int(row["message_count"]),
            )
            for row in rows
        ]
