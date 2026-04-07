from __future__ import annotations

import reflex as rx

from components import detail_card, page_shell


def about_page() -> rx.Component:
    return page_shell(
        "About The System",
        "This application implements a Retrieval-Augmented Generation workflow for semantic document search and conversational question answering.",
        rx.grid(
            detail_card(
                "Architecture",
                rx.vstack(
                    rx.text("Reflex powers the frontend, routing, and state orchestration."),
                    rx.text("LangChain manages document loading, chunking, retrieval, and prompt construction."),
                    rx.text("Chroma stores embeddings persistently, while SQLite stores sessions and messages."),
                    rx.text("Groq generates answers using only retrieved document context and recent conversation history."),
                    spacing="3",
                    align="start",
                ),
            ),
            detail_card(
                "Supported Formats",
                rx.vstack(
                    rx.text("PDF documents via PyPDFLoader."),
                    rx.text("Plain text documents via TextLoader."),
                    rx.text("Word documents via Docx2txtLoader."),
                    spacing="3",
                    align="start",
                ),
            ),
            columns={"base": "1", "md": "2"},
            spacing="4",
            width="100%",
        ),
    )
