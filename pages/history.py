from __future__ import annotations

import reflex as rx

from components import detail_card, page_shell
from states import RagState


def _session_row(session: dict[str, str]) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(session["title"], font_weight="700"),
                rx.badge(
                    rx.text(session["message_count"]),
                    rx.text("messages"),
                    color_scheme="teal",
                    variant="soft",
                ),
                justify="between",
                width="100%",
            ),
            rx.text(
                rx.cond(session["preview"] != "", session["preview"], "No messages yet."),
                color="#5b6570",
            ),
            rx.text(
                rx.fragment(
                    "Created: ",
                    session["created_at"],
                    " | Updated: ",
                    session["updated_at"],
                ),
                font_size="0.86rem",
                color="#5b6570",
            ),
            rx.button("Open in chat", color_scheme="teal", variant="outline", on_click=RagState.load_session(session["session_id"])),
            spacing="2",
            align="start",
            width="100%",
        ),
        padding="1rem",
        border="1px solid #d9d0c3",
        border_radius="18px",
        background="#fffdf8",
        width="100%",
    )


def history_page() -> rx.Component:
    return page_shell(
        "Session History",
        "Reload previous conversations from SQLite and continue working from the last saved context.",
        detail_card(
            "Saved Sessions",
            rx.cond(
                RagState.has_sessions,
                rx.vstack(
                    rx.foreach(RagState.session_summaries, _session_row),
                    spacing="3",
                    width="100%",
                ),
                rx.text("No sessions have been created yet."),
            ),
        ),
    )
