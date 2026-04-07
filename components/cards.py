from __future__ import annotations

import reflex as rx

from .theme import ACCENT, ACCENT_SOFT, BORDER, CARD_STYLE, PANEL_ALT, TEXT_MUTED, TEXT_PRIMARY


def info_card(title: str, value: rx.Var | str | int, description: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(title, text_transform="uppercase", letter_spacing="0.08em", font_size="0.78rem", color=TEXT_MUTED),
            rx.heading(value, size="7", color=TEXT_PRIMARY),
            rx.text(description, color=TEXT_MUTED),
            spacing="2",
            align="start",
        ),
        **CARD_STYLE,
    )


def detail_card(title: str, body: rx.Component, footer: rx.Component | None = None) -> rx.Component:
    children = [
        rx.heading(title, size="5", color=TEXT_PRIMARY),
        body,
    ]
    if footer is not None:
        children.append(rx.divider())
        children.append(footer)

    return rx.box(
        rx.vstack(*children, spacing="4", align="start", width="100%"),
        **CARD_STYLE,
        width="100%",
    )


def source_box(source_text: rx.Var | str) -> rx.Component:
    return rx.box(
        rx.text("Sources", font_weight="700", color=ACCENT),
        rx.text(source_text, white_space="pre-wrap", font_size="0.95rem", color=TEXT_PRIMARY),
        background=PANEL_ALT,
        border=f"1px solid {BORDER}",
        border_radius="18px",
        padding="1rem",
        width="100%",
    )
