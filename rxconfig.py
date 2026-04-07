import os

import reflex as rx
from reflex.plugins.sitemap import SitemapPlugin

NODE_BIN = r"C:\Program Files\nodejs"
os.environ["PATH"] = NODE_BIN + os.pathsep + os.environ.get("PATH", "")
os.environ.setdefault("REFLEX_USE_NPM", "true")

config = rx.Config(
    app_name="app",
    app_module_import="app",
    disable_plugins=[SitemapPlugin],
)
