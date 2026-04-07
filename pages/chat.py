from __future__ import annotations

import reflex as rx

from components import detail_card, info_card, message_bubble, page_shell, source_box
from states import RagState


def chat_page() -> rx.Component:
    return page_shell(
        "Conversational Search",
        "Ask questions against the shared knowledge base. Answers are grounded in retrieved chunks and the latest conversation turns.",
        rx.grid(
            info_card("Current session", RagState.active_session_title, "Active chat thread."),
            info_card("Indexed documents", RagState.indexed_document_count, "Files available for retrieval."),
            info_card("Vector chunks", RagState.indexed_chunk_count, "Chunked passages available to the retriever."),
            columns={"base": "1", "md": "3"},
            spacing="4",
            width="100%",
        ),
        rx.grid(
            detail_card(
                "Chat",
                rx.vstack(
                    rx.hstack(
                        rx.button("New session", color_scheme="teal", on_click=RagState.start_new_session),
                        rx.text(RagState.error_message, color="#b93815"),
                        justify="between",
                        width="100%",
                    ),
                    rx.box(
                        rx.cond(
                            RagState.has_messages,
                            rx.vstack(
                                rx.foreach(RagState.chat_messages, message_bubble),
                                spacing="3",
                                width="100%",
                            ),
                            rx.box(
                                rx.text("No messages yet. Ask a question after indexing your documents."),
                                padding="1rem",
                            ),
                        ),
                        width="100%",
                        min_height="420px",
                        max_height="720px",
                        overflow_y="auto",
                    ),
                    rx.text_area(
                        value=RagState.question,
                        on_change=RagState.set_question,
                        placeholder="Ask about your uploaded documents...",
                        min_height="140px",
                    ),
                    rx.hstack(
                        rx.button("Ask question", color_scheme="teal", on_click=RagState.ask),
                        rx.link(rx.button("Open upload page", variant="soft"), href="/upload"),
                        spacing="3",
                        wrap="wrap",
                    ),
                    spacing="4",
                    align="start",
                    width="100%",
                ),
            ),
            detail_card(
                "Latest Grounding",
                rx.cond(
                    RagState.latest_sources != "",
                    source_box(RagState.latest_sources),
                    rx.text("Citations from the latest assistant answer will appear here."),
                ),
            ),
            columns={"base": "1", "lg": "2"},
            spacing="4",
            width="100%",
        ),
    )
