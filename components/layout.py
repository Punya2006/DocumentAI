from __future__ import annotations

import reflex as rx

from .theme import ACCENT, APP_BG, BORDER, PANEL_BG, TEXT_MUTED, TEXT_PRIMARY


def _nav_link(label: str, href: str) -> rx.Component:
    return rx.link(
        rx.text(label, font_weight="600", color=TEXT_PRIMARY),
        href=href,
        text_decoration="none",
    )


def navbar() -> rx.Component:
    return rx.box(
        rx.flex(
            rx.link(
                rx.hstack(
                    rx.box(width="12px", height="12px", border_radius="999px", background=ACCENT),
                    rx.text("Document Finder", font_weight="700", font_size="1.05rem", color=TEXT_PRIMARY),
                    spacing="2",
                    align="center",
                ),
                href="/",
                text_decoration="none",
            ),
            rx.hstack(
                _nav_link("Home", "/"),
                _nav_link("Upload", "/upload"),
                _nav_link("Chat", "/chat"),
                _nav_link("History", "/history"),
                _nav_link("About", "/about"),
                spacing="5",
                wrap="wrap",
            ),
            justify="between",
            align="center",
            width="100%",
        ),
        padding="1.1rem 1.35rem",
        background=PANEL_BG,
        border=f"1px solid {BORDER}",
        border_radius="22px",
        box_shadow="0 10px 30px rgba(31, 41, 51, 0.06)",
    )


def page_shell(title: str, subtitle: str, *children: rx.Component) -> rx.Component:
    return rx.box(
        rx.container(
            rx.vstack(
                navbar(),
                rx.box(
                    rx.vstack(
                        rx.badge("Deploy-ready RAG", color_scheme="teal", variant="soft"),
                        rx.heading(title, size="8", color=TEXT_PRIMARY),
                        rx.text(subtitle, color=TEXT_MUTED, max_width="820px", line_height="1.7"),
                        spacing="3",
                        align="start",
                    ),
                    background="linear-gradient(135deg, #fff9ee 0%, #edf7f5 100%)",
                    border=f"1px solid {BORDER}",
                    border_radius="28px",
                    padding={"base": "1.5rem", "md": "2rem"},
                ),
                *children,
                spacing="5",
                width="100%",
                padding_y="2rem",
            ),
            max_width="1200px",
            padding_x={"base": "1rem", "md": "1.5rem"},
        ),
        min_height="100vh",
        background=APP_BG,
        color=TEXT_PRIMARY,
    )
