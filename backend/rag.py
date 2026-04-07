from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterable

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

from .config import Settings, settings
from .database import DatabaseClient
from .models import AnswerPayload, IndexSummary, IndexedDocumentRecord, SourceCitation


class DocumentFinderService:
    def __init__(
        self,
        settings: Settings | None = None,
        database: DatabaseClient | None = None,
        embeddings: object | None = None,
        llm: object | None = None,
    ) -> None:
        self.settings = settings or globals()["settings"]
        self.settings.ensure_directories()
        self.database = database or DatabaseClient(self.settings.database_path)
        self._embeddings = embeddings
        self._llm = llm
        self._vectorstore: Chroma | None = None
        self._splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)

    @property
    def vectorstore(self) -> Chroma:
        if self._vectorstore is None:
            self._vectorstore = Chroma(
                collection_name=self.settings.collection_name,
                embedding_function=self.embeddings,
                persist_directory=str(self.settings.chroma_dir),
            )
        return self._vectorstore

    @property
    def embeddings(self) -> object:
        if self._embeddings is None:
            self._embeddings = HuggingFaceEmbeddings(
                model_name=self.settings.embedding_model,
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embeddings

    @property
    def llm(self) -> object:
        if self._llm is None:
            if not self.settings.groq_api_key:
                raise RuntimeError(
                    "Missing GROQ_API_KEY. Add it to .env before asking questions in the chat page."
                )
            self._llm = ChatGroq(
                api_key=self.settings.groq_api_key,
                model_name=self.settings.groq_model,
                temperature=0.1,
            )
        return self._llm

    def create_session(self) -> str:
        timestamp = self._now()
        return self.database.create_session(created_at=timestamp)

    def list_sessions(self) -> list[dict[str, str]]:
        return [session.to_dict() for session in self.database.list_sessions()]

    def list_indexed_documents(self) -> list[dict[str, str]]:
        return [record.to_dict() for record in self.database.list_documents()]

    def get_dashboard_stats(self) -> dict[str, int]:
        return self.database.get_document_stats()

    def get_session_messages(self, session_id: str) -> list[dict[str, str]]:
        messages = self.database.get_session_messages(session_id)
        return [
            {
                "id": str(message["id"]),
                "role": str(message["role"]),
                "content": str(message["content"]),
                "created_at": str(message["created_at"]),
                "citations": self._format_sources(message["sources"]),
            }
            for message in messages
        ]

    def index_documents(self, file_paths: Iterable[str | Path]) -> IndexSummary:
        summary = IndexSummary()
        for raw_path in file_paths:
            path = Path(raw_path)
            if not path.exists():
                summary.warnings.append(f"{path.name} was not found on disk.")
                continue

            if path.suffix.lower() not in self.settings.supported_extensions:
                summary.warnings.append(
                    f"{path.name} is not supported. Use PDF, TXT, or DOCX files."
                )
                continue

            file_hash = self._hash_file(path)
            existing_hash = self.database.get_document_by_hash(file_hash)
            if existing_hash is not None:
                summary.skipped_files += 1
                summary.warnings.append(f"{path.name} is already indexed and was skipped.")
                continue

            existing_path = self.database.get_document_by_path(str(path))
            if existing_path is not None and existing_path["file_hash"] != file_hash:
                self._delete_file_chunks(
                    file_hash=existing_path["file_hash"],
                    chunk_count=int(existing_path["chunk_count"]),
                )
                self.database.delete_document(existing_path["file_hash"])

            uploaded_at = self._now()
            loaded_documents = self._load_file(path)
            if not loaded_documents:
                summary.warnings.append(f"{path.name} did not contain extractable text.")
                continue

            normalized_documents = self._normalize_documents(
                documents=loaded_documents,
                source_path=path,
                file_hash=file_hash,
                uploaded_at=uploaded_at,
            )
            chunked_documents = [
                chunk
                for chunk in self._splitter.split_documents(normalized_documents)
                if chunk.page_content and chunk.page_content.strip()
            ]

            if not chunked_documents:
                summary.warnings.append(f"{path.name} did not produce any searchable chunks.")
                continue

            chunk_ids: list[str] = []
            for index, chunk in enumerate(chunked_documents):
                chunk_id = f"{file_hash}:{index}"
                chunk_ids.append(chunk_id)
                chunk.metadata["chunk_id"] = chunk_id
                chunk.metadata["chunk_index"] = index
                chunk.metadata["page_or_chunk"] = self._page_label(chunk.metadata, index)

            self.vectorstore.add_documents(chunked_documents, ids=chunk_ids)

            self.database.upsert_document(
                IndexedDocumentRecord(
                    source_name=path.name,
                    source_path=str(path),
                    file_hash=file_hash,
                    uploaded_at=uploaded_at,
                    indexed_at=self._now(),
                    chunk_count=len(chunked_documents),
                )
            )

            summary.indexed_files += 1
            summary.indexed_chunks += len(chunked_documents)

        return summary

    def answer_question(self, question: str, session_id: str | None) -> AnswerPayload:
        clean_question = question.strip()
        if not clean_question:
            raise ValueError("Question cannot be empty.")

        if not session_id or not self.database.session_exists(session_id):
            session_id = self.create_session()

        timestamp = self._now()
        self.database.add_message(
            session_id=session_id,
            role="user",
            content=clean_question,
            sources=[],
            created_at=timestamp,
            message_id=str(uuid.uuid4()),
        )
        self.database.touch_session(session_id, updated_at=timestamp, title_hint=self._title_from_question(clean_question))

        if self.database.get_document_stats()["document_count"] == 0:
            empty_answer = (
                "I don't have enough information yet because no documents have been indexed. "
                "Upload PDF, TXT, or DOCX files on the Upload page first."
            )
            assistant_id = self.database.add_message(
                session_id=session_id,
                role="assistant",
                content=empty_answer,
                sources=[],
                created_at=self._now(),
            )
            return AnswerPayload(
                answer=empty_answer,
                sources=[],
                session_id=session_id,
                message_id=assistant_id,
            )

        documents = self._retrieve_documents(clean_question)
        if not documents:
            insufficient_answer = (
                "I don't have enough information in the indexed documents to answer that confidently."
            )
            assistant_id = self.database.add_message(
                session_id=session_id,
                role="assistant",
                content=insufficient_answer,
                sources=[],
                created_at=self._now(),
            )
            return AnswerPayload(
                answer=insufficient_answer,
                sources=[],
                session_id=session_id,
                message_id=assistant_id,
            )

        sources = self._build_sources(documents)
        prompt = self._build_prompt(
            question=clean_question,
            history=self.database.get_recent_messages(session_id, limit=6),
            documents=documents,
        )

        try:
            response = self.llm.invoke(prompt)
            answer_text = getattr(response, "content", str(response)).strip()
        except Exception as exc:
            answer_text = (
                "I couldn't generate an answer from Groq right now. "
                f"Please check the API key and service availability. Details: {exc}"
            )
            sources = []

        assistant_id = self.database.add_message(
            session_id=session_id,
            role="assistant",
            content=answer_text,
            sources=sources,
            created_at=self._now(),
        )
        self.database.touch_session(session_id, updated_at=self._now())

        return AnswerPayload(
            answer=answer_text,
            sources=sources,
            session_id=session_id,
            message_id=assistant_id,
        )

    def _load_file(self, source_path: Path) -> list[Document]:
        suffix = source_path.suffix.lower()
        if suffix == ".pdf":
            return PyPDFLoader(str(source_path)).load()
        if suffix == ".txt":
            return TextLoader(str(source_path), encoding="utf-8").load()
        if suffix == ".docx":
            return Docx2txtLoader(str(source_path)).load()
        return []

    def _normalize_documents(
        self,
        documents: list[Document],
        source_path: Path,
        file_hash: str,
        uploaded_at: str,
    ) -> list[Document]:
        normalized: list[Document] = []
        for document in documents:
            metadata = dict(document.metadata)
            metadata.update(
                {
                    "source_name": source_path.name,
                    "source_path": str(source_path),
                    "file_hash": file_hash,
                    "uploaded_at": uploaded_at,
                }
            )
            metadata["page_or_chunk"] = self._page_label(metadata, None)
            normalized.append(Document(page_content=document.page_content, metadata=metadata))
        return normalized

    def _retrieve_documents(self, question: str) -> list[Document]:
        try:
            matches = self.vectorstore.similarity_search_with_relevance_scores(question, k=4)
            if matches:
                relevant = [document for document, score in matches if score is None or score >= 0.15]
                return relevant or [document for document, _ in matches[:1]]
        except Exception:
            pass

        try:
            return self.vectorstore.similarity_search(question, k=4)
        except Exception:
            return []

    def _build_prompt(
        self,
        question: str,
        history: list[dict[str, object]],
        documents: list[Document],
    ) -> str:
        history_block = "\n".join(
            f"{message['role'].title()}: {message['content']}" for message in history[-6:]
        )
        context_block = "\n\n".join(
            (
                f"Source: {document.metadata.get('source_name', 'Unknown source')}\n"
                f"Location: {document.metadata.get('page_or_chunk', 'Chunk')}\n"
                f"Content: {document.page_content.strip()}"
            )
            for document in documents
        )
        return (
            "You are an AI document finder. Answer using only the retrieved context.\n"
            "If the context is insufficient, say so clearly.\n"
            "Use short paragraphs and keep the answer factual.\n\n"
            f"Conversation History:\n{history_block or 'No previous messages.'}\n\n"
            f"Retrieved Context:\n{context_block}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )

    def _build_sources(self, documents: list[Document]) -> list[SourceCitation]:
        seen: set[tuple[str, str]] = set()
        citations: list[SourceCitation] = []
        for document in documents:
            source_name = str(document.metadata.get("source_name", "Unknown source"))
            page_or_chunk = str(document.metadata.get("page_or_chunk", "Chunk"))
            dedupe_key = (source_name, page_or_chunk)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            citations.append(
                SourceCitation(
                    source_name=source_name,
                    source_path=str(document.metadata.get("source_path", "")),
                    page_or_chunk=page_or_chunk,
                    excerpt=self._excerpt(document.page_content),
                )
            )
        return citations

    def _delete_file_chunks(self, file_hash: str, chunk_count: int) -> None:
        chunk_ids = [f"{file_hash}:{index}" for index in range(chunk_count)]
        if chunk_ids:
            self.vectorstore.delete(ids=chunk_ids)

    def _hash_file(self, file_path: Path) -> str:
        return hashlib.sha256(file_path.read_bytes()).hexdigest()

    def _page_label(self, metadata: dict[str, object], chunk_index: int | None) -> str:
        page = metadata.get("page")
        if isinstance(page, int):
            return f"Page {page + 1}"
        if isinstance(page, str) and page.isdigit():
            return f"Page {int(page) + 1}"
        if chunk_index is not None:
            return f"Chunk {chunk_index + 1}"
        return "Chunk"

    def _format_sources(self, raw_sources: object) -> str:
        if not isinstance(raw_sources, list):
            return ""
        lines: list[str] = []
        for item in raw_sources:
            if not isinstance(item, dict):
                continue
            source_name = str(item.get("source_name", "Unknown source"))
            page_or_chunk = str(item.get("page_or_chunk", "Chunk"))
            excerpt = str(item.get("excerpt", "")).strip()
            line = f"{source_name} | {page_or_chunk}"
            if excerpt:
                line = f"{line} | {excerpt}"
            lines.append(line)
        return "\n".join(lines)

    def _excerpt(self, content: str, limit: int = 180) -> str:
        normalized = re.sub(r"\s+", " ", content).strip()
        if len(normalized) <= limit:
            return normalized
        return f"{normalized[: limit - 3].rstrip()}..."

    def _title_from_question(self, question: str) -> str:
        title = re.sub(r"\s+", " ", question).strip()
        return title[:60] if len(title) > 60 else title

    def _now(self) -> str:
        return datetime.now(UTC).replace(microsecond=0).isoformat()


rag_service = DocumentFinderService(settings=settings)
