# AI Based Document Finder

A deploy-ready Retrieval-Augmented Generation (RAG) application built with Reflex, LangChain, Chroma, SQLite, and Groq.

## Features

- Upload and index PDF, TXT, and DOCX files
- Persistent Chroma vector store in `data/chroma/`
- Persistent session and message history in `data/app.db`
- Conversational question answering with source grounding
- History page to reopen earlier sessions
- Automated backend tests for loading, indexing, answer generation, follow-up context, and persistence

## Project Structure

- `app.py`: Reflex app entrypoint
- `backend/`: config, persistence, and RAG service
- `components/`: shared Reflex UI components
- `pages/`: Home, Upload, Chat, History, and About pages
- `states/`: Reflex state and event handlers
- `tests/`: automated backend tests
- `documents/`: uploaded files
- `data/`: SQLite database and Chroma persistence

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Copy `.env.example` values into `.env` and provide your Groq API key.

Recommended `.env` keys:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHROMA_DIR=data/chroma
UPLOAD_DIR=documents
DATABASE_URL=sqlite:///data/app.db
MAX_FILE_SIZE_MB=20
```

## Run The App

```powershell
reflex run
```

Open the Upload page, save your files, index them, and then switch to Chat.

## Run Tests

```powershell
pytest
```

## Notes

- The app reads `GROQ_API_KEY` and also tolerates the mixed-case `Groq_API_KEY` key already present in your current `.env`.
- Answers are instructed to stay grounded in retrieved content. If the documents do not contain enough information, the assistant should say so.
- Uploaded files and local persistence are designed for a local or server-hosted deployment where the filesystem remains available between restarts.
