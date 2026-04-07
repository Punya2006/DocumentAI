from __future__ import annotations

import reflex as rx

from pages import about_page, chat_page, history_page, home_page, upload_page
from states import RagState


app = rx.App(
    style={
        "font_family": "'Trebuchet MS', 'Segoe UI Variable', sans-serif",
    },
    stylesheets=["/styles.css"],
)

app.add_page(home_page, route="/", title="AI Based Document Finder", on_load=RagState.initialize_dashboard)
app.add_page(upload_page, route="/upload", title="Upload Documents", on_load=RagState.initialize_dashboard)
app.add_page(chat_page, route="/chat", title="Chat With Documents", on_load=RagState.initialize_chat)
app.add_page(history_page, route="/history", title="Session History", on_load=RagState.refresh_history)
app.add_page(about_page, route="/about", title="About", on_load=RagState.initialize_dashboard)
