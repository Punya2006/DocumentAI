from __future__ import annotations

import reflex as rx

from .theme import ASSISTANT_BUBBLE, BORDER, TEXT_MUTED, TEXT_PRIMARY, USER_BUBBLE


def message_bubble(message: dict[str, str]) -> rx.Component:
    is_user = message["role"] == "user"

    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(
                    rx.cond(is_user, "You", "Assistant"),
                    font_weight="700",
                    color=TEXT_PRIMARY,
                ),
                rx.text(message["created_at"], font_size="0.82rem", color=TEXT_MUTED),
                justify="between",
                width="100%",
            ),
            rx.text(message["content"], white_space="pre-wrap", color=TEXT_PRIMARY, line_height="1.7"),
            rx.cond(
                message["citations"] != "",
                rx.box(
                    rx.text("Grounding", font_weight="700", font_size="0.9rem", color=TEXT_PRIMARY),
                    rx.text(
                        message["citations"],
                        white_space="pre-wrap",
                        font_size="0.9rem",
                        color=TEXT_MUTED,
                        line_height="1.6",
                    ),
                    background="#fffdf8",
                    border=f"1px solid {BORDER}",
                    border_radius="16px",
                    padding="0.9rem",
                    width="100%",
                ),
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        background=rx.cond(is_user, USER_BUBBLE, ASSISTANT_BUBBLE),
        border=f"1px solid {BORDER}",
        border_radius="22px",
        padding="1rem 1.1rem",
        width="100%",
    )
