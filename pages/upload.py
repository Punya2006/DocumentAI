from __future__ import annotations

import reflex as rx

from components import detail_card, page_shell
from states import RagState


UPLOAD_ID = "document_upload"


def _document_row(document: dict[str, str]) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(document["source_name"], font_weight="700"),
            rx.text(document["source_path"], font_size="0.88rem", color="#5b6570"),
            rx.text(
                f"Indexed at {document['indexed_at']} | {document['chunk_count']} chunks",
                font_size="0.86rem",
                color="#5b6570",
            ),
            spacing="1",
            align="start",
        ),
        padding="0.9rem",
        border="1px solid #d9d0c3",
        border_radius="16px",
        width="100%",
        background="#fffdf8",
    )


def upload_page() -> rx.Component:
    return page_shell(
        "Upload And Index Documents",
        "Save files into the shared document store, then build or refresh the persistent Chroma knowledge base.",
        rx.grid(
            detail_card(
                "Upload Queue",
                rx.vstack(
                    rx.upload(
                        rx.vstack(
                            rx.icon(tag="upload"),
                            rx.heading("Drop documents here", size="5"),
                            rx.text("Supports PDF, TXT, and DOCX files up to 20 MB by default."),
                            spacing="3",
                            align="center",
                            width="100%",
                        ),
                        id=UPLOAD_ID,
                        accept={
                            ".pdf": ["application/pdf"],
                            ".txt": ["text/plain"],
                            ".docx": [
                                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            ],
                        },
                        border="2px dashed #16697a",
                        border_radius="22px",
                        padding="2.5rem 1rem",
                        width="100%",
                        multiple=True,
                        max_files=10,
                    ),
                    rx.box(
                        rx.text("Selected files", font_weight="700"),
                        rx.foreach(
                            rx.selected_files(UPLOAD_ID),
                            lambda filename: rx.text(filename, font_size="0.92rem"),
                        ),
                        width="100%",
                    ),
                    rx.hstack(
                        rx.button(
                            "Save uploads",
                            color_scheme="teal",
                            on_click=[
                                RagState.handle_upload(rx.upload_files(upload_id=UPLOAD_ID)),
                                rx.clear_selected_files(UPLOAD_ID),
                            ],
                        ),
                        rx.button("Index documents", variant="outline", on_click=RagState.ingest_documents),
                        spacing="3",
                        wrap="wrap",
                    ),
                    rx.text(RagState.upload_status, white_space="pre-wrap", color="#5b6570"),
                    rx.text(RagState.ingest_status, white_space="pre-wrap", color="#5b6570"),
                    spacing="4",
                    align="start",
                    width="100%",
                ),
            ),
            detail_card(
                "Indexed Document Catalog",
                rx.cond(
                    RagState.has_indexed_documents,
                    rx.vstack(
                        rx.foreach(RagState.indexed_documents, _document_row),
                        spacing="3",
                        width="100%",
                    ),
                    rx.text("No documents have been indexed yet."),
                ),
            ),
            columns={"base": "1", "lg": "2"},
            spacing="4",
            width="100%",
        ),
    )
