from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_environment() -> None:
    load_dotenv(ROOT_DIR / ".env", override=False)


def _normalize_model_name(raw_value: str | None, default: str) -> str:
    if not raw_value:
        return default

    cleaned = raw_value.strip().strip(",")
    match = re.search(r"model\s*=\s*['\"]([^'\"]+)['\"]", cleaned)
    if match:
        return match.group(1).strip()

    cleaned = cleaned.strip("\"'")
    return cleaned or default


def _parse_database_path(database_url: str) -> Path:
    if database_url.startswith("sqlite:///"):
        raw_path = database_url.removeprefix("sqlite:///")
    else:
        raw_path = database_url

    path = Path(raw_path)
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path


def _parse_directory(raw_value: str, default: str) -> Path:
    path = Path(raw_value or default)
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path


def _parse_int(raw_value: str | None, default: int) -> int:
    try:
        return int(raw_value) if raw_value else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str
    groq_api_key: str | None
    groq_model: str
    embedding_model: str
    chroma_dir: Path
    upload_dir: Path
    database_url: str
    database_path: Path
    max_file_size_mb: int
    collection_name: str = "knowledge_base"
    supported_extensions: tuple[str, ...] = (".pdf", ".txt", ".docx")

    def ensure_directories(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @classmethod
    def from_env(cls) -> "Settings":
        _load_environment()

        database_url = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
        upload_dir = _parse_directory(os.getenv("UPLOAD_DIR", "documents"), "documents")

        settings = cls(
            app_name=os.getenv("APP_NAME", "AI Based Document Finder"),
            groq_api_key=os.getenv("GROQ_API_KEY") or os.getenv("Groq_API_KEY"),
            groq_model=_normalize_model_name(
                os.getenv("GROQ_MODEL") or os.getenv("model"),
                "llama-3.1-8b-instant",
            ),
            embedding_model=os.getenv(
                "EMBEDDING_MODEL",
                "sentence-transformers/all-MiniLM-L6-v2",
            ),
            chroma_dir=_parse_directory(os.getenv("CHROMA_DIR", "data/chroma"), "data/chroma"),
            upload_dir=upload_dir,
            database_url=database_url,
            database_path=_parse_database_path(database_url),
            max_file_size_mb=_parse_int(os.getenv("MAX_FILE_SIZE_MB"), 20),
        )
        settings.ensure_directories()
        os.environ.setdefault("REFLEX_UPLOADED_FILES_DIR", str(upload_dir))
        return settings


settings = Settings.from_env()
