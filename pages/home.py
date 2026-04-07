from __future__ import annotations

import reflex as rx

from components import detail_card, info_card, page_shell
from states import RagState


def home_page() -> rx.Component:
    return page_shell(
        "AI Based Document Finder",
        "Upload your private documents, build a persistent vector index, and ask grounded questions with citations and conversation history.",
        rx.grid(
            info_card("Indexed documents", RagState.indexed_document_count, "Persistent document records in SQLite."),
            info_card("Vector chunks", RagState.indexed_chunk_count, "Searchable chunks stored in Chroma."),
            info_card("Chat sessions", RagState.session_count, "Conversation sessions that survive app restarts."),
            columns={"base": "1", "md": "3"},
            spacing="4",
            width="100%",
        ),
        rx.grid(
            detail_card(
                "Workflow",
                rx.vstack(
                    rx.text("1. Upload PDF, TXT, or DOCX files on the Upload page."),
                    rx.text("2. Index those files into the shared knowledge base."),
                    rx.text("3. Ask questions in Chat and review citations for every grounded answer."),
                    spacing="3",
                    align="start",
                ),
            ),
            detail_card(
                "What This App Delivers",
                rx.vstack(
                    rx.text("Grounded answers generated only from retrieved context."),
                    rx.text("Persistent chat history and reloadable sessions."),
                    rx.text("Deploy-ready local storage layout with clear environment-based configuration."),
                    spacing="3",
                    align="start",
                ),
            ),
            columns={"base": "1", "md": "2"},
            spacing="4",
            width="100%",
        ),
    )
