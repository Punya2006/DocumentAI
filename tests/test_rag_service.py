from __future__ import annotations

from tests.conftest import write_text_file


DOC_TEXT = (
    "Reflex powers the frontend of the document finder. "
    "Groq generates grounded answers with citations."
)


def test_index_documents_creates_persistent_records(build_service):
    service = build_service()
    path = write_text_file(service.settings.upload_dir / "architecture.txt", DOC_TEXT)

    summary = service.index_documents([path])

    assert summary.indexed_files == 1
    assert summary.indexed_chunks >= 1
    assert service.get_dashboard_stats()["document_count"] == 1
    assert len(service.list_indexed_documents()) == 1


def test_answer_generation_returns_grounded_citations(build_service):
    service = build_service()
    path = write_text_file(service.settings.upload_dir / "architecture.txt", DOC_TEXT)
    service.index_documents([path])

    payload = service.answer_question("What powers the frontend?", None)

    assert "Reflex powers the frontend" in payload.answer
    assert payload.sources
    assert payload.sources[0].source_name == "architecture.txt"


def test_answer_without_documents_reports_insufficient_information(build_service):
    service = build_service()

    payload = service.answer_question("What powers the frontend?", None)

    assert "no documents have been indexed" in payload.answer.lower()
    assert payload.sources == []


def test_follow_up_question_uses_recent_history(build_service):
    service = build_service()
    path = write_text_file(service.settings.upload_dir / "architecture.txt", DOC_TEXT)
    service.index_documents([path])

    first = service.answer_question("Tell me about Reflex.", None)
    second = service.answer_question("What framework handles the frontend?", first.session_id)

    assert "prior conversation context" in second.answer


def test_persistence_reloads_sessions_and_vectors(build_service):
    service_one = build_service()
    path = write_text_file(service_one.settings.upload_dir / "architecture.txt", DOC_TEXT)
    service_one.index_documents([path])
    payload = service_one.answer_question("What generates grounded answers?", None)

    service_two = build_service()

    assert service_two.get_dashboard_stats()["document_count"] == 1
    assert len(service_two.list_sessions()) == 1
    assert len(service_two.get_session_messages(payload.session_id)) == 2

    follow_up = service_two.answer_question("What framework handles the frontend?", payload.session_id)
    assert "Reflex powers the frontend" in follow_up.answer
