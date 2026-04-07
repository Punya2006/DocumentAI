from __future__ import annotations

import re
from pathlib import Path

import reflex as rx
from starlette.datastructures import UploadFile

from backend import rag_service, settings


class RagState(rx.State):
    question: str = ""
    active_session_id: str = ""
    active_session_title: str = "New session"
    upload_status: str = "No files uploaded yet."
    ingest_status: str = "No indexing run yet."
    error_message: str = ""
    latest_sources: str = ""
    uploaded_files: list[str] = []
    indexed_documents: list[dict[str, str]] = []
    session_summaries: list[dict[str, str]] = []
    chat_messages: list[dict[str, str]] = []
    indexed_document_count: int = 0
    indexed_chunk_count: int = 0
    session_count: int = 0

    @rx.var
    def has_messages(self) -> bool:
        return len(self.chat_messages) > 0

    @rx.var
    def has_indexed_documents(self) -> bool:
        return len(self.indexed_documents) > 0

    @rx.var
    def has_sessions(self) -> bool:
        return len(self.session_summaries) > 0

    @rx.event
    def set_question(self, value: str) -> None:
        self.question = value

    @rx.event
    def initialize_dashboard(self) -> None:
        self._refresh_stats()
        self.indexed_documents = rag_service.list_indexed_documents()
        self.session_summaries = rag_service.list_sessions()

    @rx.event
    def initialize_chat(self) -> None:
        self._refresh_stats()
        self.session_summaries = rag_service.list_sessions()
        self.indexed_documents = rag_service.list_indexed_documents()
        if not self.active_session_id:
            self.active_session_id = rag_service.create_session()
        self.chat_messages = rag_service.get_session_messages(self.active_session_id)
        self.active_session_title = self._title_for_session(self.active_session_id)

    @rx.event
    def refresh_history(self) -> None:
        self.session_summaries = rag_service.list_sessions()
        self.session_count = len(self.session_summaries)

    @rx.event
    def start_new_session(self):
        self.active_session_id = rag_service.create_session()
        self.active_session_title = "New session"
        self.chat_messages = []
        self.question = ""
        self.latest_sources = ""
        self.error_message = ""
        self.session_summaries = rag_service.list_sessions()
        self.session_count = len(self.session_summaries)
        return rx.redirect("/chat")

    @rx.event
    def load_session(self, session_id: str):
        self.active_session_id = session_id
        self.chat_messages = rag_service.get_session_messages(session_id)
        self.active_session_title = self._title_for_session(session_id)
        self.latest_sources = self.chat_messages[-1]["citations"] if self.chat_messages else ""
        return rx.redirect("/chat")

    @rx.event
    async def handle_upload(self, files: list[UploadFile]) -> None:
        if not files:
            self.upload_status = "Choose at least one file before saving uploads."
            return

        saved_paths: list[str] = []
        warnings: list[str] = []
        for upload in files:
            original_name = upload.filename or "document"
            extension = Path(original_name).suffix.lower()
            if extension not in settings.supported_extensions:
                warnings.append(f"{original_name} skipped because the format is not supported.")
                continue

            content = await upload.read()
            if len(content) > settings.max_file_size_bytes:
                warnings.append(
                    f"{original_name} skipped because it is larger than {settings.max_file_size_mb} MB."
                )
                continue

            safe_name = self._safe_filename(original_name)
            target_path = settings.upload_dir / safe_name
            target_path.write_bytes(content)
            saved_paths.append(str(target_path))

        self.uploaded_files = saved_paths
        if saved_paths:
            self.upload_status = f"Saved {len(saved_paths)} file(s) to {settings.upload_dir}."
        else:
            self.upload_status = "No files were saved."

        if warnings:
            suffix = "\n".join(warnings)
            self.upload_status = f"{self.upload_status}\n{suffix}"

    @rx.event
    def ingest_documents(self) -> None:
        files_to_index = self.uploaded_files or [
            str(path) for path in settings.upload_dir.iterdir() if path.suffix.lower() in settings.supported_extensions
        ]
        if not files_to_index:
            self.ingest_status = "Upload at least one PDF, TXT, or DOCX file before indexing."
            return

        try:
            summary = rag_service.index_documents(files_to_index)
        except Exception as exc:
            self.ingest_status = f"Indexing failed: {exc}"
            return

        parts = [
            f"Indexed files: {summary.indexed_files}",
            f"Skipped files: {summary.skipped_files}",
            f"Chunks stored: {summary.indexed_chunks}",
        ]
        if summary.warnings:
            parts.append("Warnings: " + " | ".join(summary.warnings))
        self.ingest_status = " | ".join(parts)
        self.indexed_documents = rag_service.list_indexed_documents()
        self._refresh_stats()

    @rx.event
    def ask(self) -> None:
        if not self.question.strip():
            self.error_message = "Enter a question before sending it to the assistant."
            return

        try:
            payload = rag_service.answer_question(self.question, self.active_session_id)
        except Exception as exc:
            self.error_message = f"Unable to answer the question: {exc}"
            return

        self.active_session_id = payload.session_id
        self.question = ""
        self.error_message = ""
        self.chat_messages = rag_service.get_session_messages(payload.session_id)
        self.latest_sources = self.chat_messages[-1]["citations"] if self.chat_messages else ""
        self.session_summaries = rag_service.list_sessions()
        self.active_session_title = self._title_for_session(payload.session_id)
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        stats = rag_service.get_dashboard_stats()
        self.indexed_document_count = stats["document_count"]
        self.indexed_chunk_count = stats["chunk_count"]
        self.session_count = stats["session_count"]

    def _safe_filename(self, filename: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._")
        return cleaned or "document"

    def _title_for_session(self, session_id: str) -> str:
        for session in self.session_summaries:
            if session["session_id"] == session_id:
                return session["title"]
        return "New session"
