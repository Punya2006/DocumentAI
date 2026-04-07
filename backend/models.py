from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class SourceCitation:
    source_name: str
    source_path: str
    page_or_chunk: str
    excerpt: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class AnswerPayload:
    answer: str
    sources: list[SourceCitation]
    session_id: str
    message_id: str

    def to_dict(self) -> dict[str, object]:
        return {
            "answer": self.answer,
            "sources": [source.to_dict() for source in self.sources],
            "session_id": self.session_id,
            "message_id": self.message_id,
        }


@dataclass(slots=True)
class IndexSummary:
    indexed_files: int = 0
    skipped_files: int = 0
    indexed_chunks: int = 0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class ChatSessionSummary:
    session_id: str
    title: str
    created_at: str
    updated_at: str
    preview: str
    message_count: int

    def to_dict(self) -> dict[str, str]:
        return {
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "preview": self.preview,
            "message_count": str(self.message_count),
        }


@dataclass(slots=True)
class IndexedDocumentRecord:
    source_name: str
    source_path: str
    file_hash: str
    uploaded_at: str
    indexed_at: str
    chunk_count: int

    def to_dict(self) -> dict[str, str]:
        return {
            "source_name": self.source_name,
            "source_path": self.source_path,
            "file_hash": self.file_hash,
            "uploaded_at": self.uploaded_at,
            "indexed_at": self.indexed_at,
            "chunk_count": str(self.chunk_count),
        }
