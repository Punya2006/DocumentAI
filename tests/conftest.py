from __future__ import annotations

import hashlib
import math
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage
from reportlab.pdfgen import canvas

from backend.config import Settings
from backend.database import DatabaseClient
from backend.rag import DocumentFinderService


class FakeEmbeddings(Embeddings):
    def __init__(self, dimensions: int = 32) -> None:
        self.dimensions = dimensions

    def _vectorize(self, text: str) -> list[float]:
        values = [0.0] * self.dimensions
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            values[digest[0] % self.dimensions] += 1.0
        length = math.sqrt(sum(value * value for value in values)) or 1.0
        return [value / length for value in values]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vectorize(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vectorize(text)


class FakeLLM:
    def invoke(self, prompt: str) -> AIMessage:
        if "Question: What framework handles the frontend?" in prompt and "Tell me about Reflex." in prompt:
            return AIMessage(
                content="Reflex handles the frontend and this answer used prior conversation context."
            )

        match = re.search(r"Content: (.+)", prompt)
        if match:
            sentence = match.group(1).split(".")[0].strip()
            return AIMessage(content=f"Grounded answer: {sentence}.")

        return AIMessage(
            content="I don't have enough information in the indexed documents to answer that confidently."
        )


@pytest.fixture
def build_service(tmp_path: Path):
    def _factory() -> DocumentFinderService:
        base_dir = tmp_path / "workspace"
        upload_dir = base_dir / "documents"
        chroma_dir = base_dir / "chroma"
        database_path = base_dir / "app.db"
        test_settings = Settings(
            app_name="Test Document Finder",
            groq_api_key="test-key",
            groq_model="llama-3.1-8b-instant",
            embedding_model="fake-embedding-model",
            chroma_dir=chroma_dir,
            upload_dir=upload_dir,
            database_url=f"sqlite:///{database_path}",
            database_path=database_path,
            max_file_size_mb=20,
        )
        test_settings.ensure_directories()
        database = DatabaseClient(test_settings.database_path)
        return DocumentFinderService(
            settings=test_settings,
            database=database,
            embeddings=FakeEmbeddings(),
            llm=FakeLLM(),
        )

    return _factory


def write_text_file(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def write_pdf_file(path: Path, text: str) -> Path:
    pdf = canvas.Canvas(str(path))
    pdf.drawString(72, 720, text)
    pdf.save()
    return path


def write_docx_file(path: Path, text: str) -> Path:
    document_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:r>
        <w:t>{escape(text)}</w:t>
      </w:r>
    </w:p>
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>
    </w:sectPr>
  </w:body>
</w:document>
'''
    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
'''
    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
'''
    document_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>
'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document_xml)
        archive.writestr("word/_rels/document.xml.rels", document_rels)
    return path
