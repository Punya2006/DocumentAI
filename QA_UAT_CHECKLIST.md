# QA And UAT Checklist

## 1. Document Ingestion Validation

- Upload at least one `.pdf`, one `.txt`, and one `.docx` file on `/upload`.
- Confirm the files are saved successfully and appear in the indexed document catalog after indexing.
- Expected result: the ingest status reports indexed files and chunk counts without fatal errors.

## 2. Vector Embedding Generation

- Trigger indexing for the uploaded files.
- Confirm `data/chroma/` is created and `data/app.db` records the indexed documents.
- Expected result: the dashboard stats show document and chunk counts greater than zero.

## 3. RAG Answer Generation

- Ask a question whose answer is clearly present in one of the uploaded documents.
- Confirm the assistant answer is grounded in the document content and the grounding box lists source details.
- Expected result: the answer is coherent, factual, and includes source information.

## 4. Conversational Context Handling

- Ask an initial question, then a follow-up that depends on the prior answer.
- Confirm the session remains in history and the follow-up answer reflects previous context.
- Expected result: the chat stays within the same session and the answer remains context-aware.

## Acceptance Targets

- Supported files ingest successfully.
- Indexed vectors persist across app restarts.
- Sessions reopen from the History page.
- Typical small-corpus answers return in under 8 seconds on a development machine.
