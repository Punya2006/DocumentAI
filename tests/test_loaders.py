from __future__ import annotations

from tests.conftest import write_docx_file, write_pdf_file, write_text_file


def test_txt_loader_reads_text(build_service):
    service = build_service()
    path = write_text_file(
        service.settings.upload_dir / "sample.txt",
        "Reflex powers the frontend of the document finder.",
    )

    documents = service._load_file(path)

    assert documents
    assert "Reflex powers the frontend" in documents[0].page_content


def test_pdf_loader_reads_text(build_service):
    service = build_service()
    path = write_pdf_file(
        service.settings.upload_dir / "sample.pdf",
        "Groq generates grounded answers.",
    )

    documents = service._load_file(path)

    assert documents
    assert any("Groq generates grounded answers" in document.page_content for document in documents)


def test_docx_loader_reads_text(build_service):
    service = build_service()
    path = write_docx_file(
        service.settings.upload_dir / "sample.docx",
        "Conversation history is stored in SQLite.",
    )

    documents = service._load_file(path)

    assert documents
    assert "Conversation history is stored in SQLite" in documents[0].page_content
