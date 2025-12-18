# Realtime Voice RAG Agent

A realtime, voice-first Retrieval-Augmented Generation (RAG) assistant with:

- **Streaming ASR + LLM reasoning** in Python (FastAPI + WebSocket)
- **Vector DB memory** via Pinecone
- **LangGraph agents** for multi-turn reasoning
- **Web frontend** for live microphone input and knowledge base uploads

This repo is being built incrementally with production-style architecture. See `CHANGELOG.md` for a detailed, versioned history of changes.

---

## Features

- **Realtime voice chat over WebSocket**
  - Browser streams raw audio frames to `ws://localhost:8001/ws`
  - Server chunks audio, runs Whisper (`whisper-1`) for transcription
  - Cleans transcripts (removes boilerplate/outro lines, de-duplicates, filters junk)

- **RAG pipeline with Pinecone**
  - `/ingest` endpoint to upload and index text documents
  - Text chunking with overlap, OpenAI embeddings (`text-embedding-3-small`)
  - Upserts chunks into a Pinecone index with rich metadata
  - Retrieval module queries Pinecone for top-k relevant chunks

- **LangGraph-based agent**
  - Graph with explicit **retrieve → answer** flow
  - `answer.py` uses GPT-4o-mini with a strict system prompt (no hallucinations)
  - Supports short-term **chat history** for multi-turn conversations

- **Streaming responses + TTS**
  - Agent streams answer tokens over WebSocket (`agent_token` events)
  - Final answer is synthesized with `gpt-4o-mini-tts` and streamed as binary audio
  - Browser decodes and plays TTS audio using `AudioContext`

- **Web UI (`apps/web/mic.html`)**
  - **Knowledge Base panel** to upload a document and send it to `/ingest`
  - **Voice Chat panel** with Start / Stop buttons
  - Live log output, streaming assistant tokens, and TTS playback

---

## Architecture Overview

- **Service**: `services/voice-python`
  - `app/main.py` – FastAPI app, routes, and WebSocket endpoint
  - `app/ws.py` – WebSocket handler: audio ingestion, Whisper, agent + TTS
  - `app/ingest.py` – Text chunking + embeddings + Pinecone upsert
  - `app/retrieve.py` – Embedding + Pinecone semantic search
  - `app/answer.py` – GPT-4o-mini answer generation with context + chat history
  - `app/agents.py` – LangGraph agent wiring (retrieve → answer)
  - `app/vectorstore.py` – Pinecone client + index bootstrap
  - `app/config.py` – Pydantic settings, `.env` loading

- **Web**: `apps/web/mic.html`
  - Minimal HTML + JS for mic capture, WebSocket client, TTS playback
  - Knowledge base upload UI wired to `/ingest`

---

## Getting Started

### 1. Prerequisites

- Python **3.11**
- A Pinecone account + index
- An OpenAI API key (for Whisper, embeddings, GPT-4o-mini, and TTS)

### 2. Environment

Create a `.env` file in `services/voice-python`:

```bash
cd services/voice-python
cp .env.example .env  # if you have one, otherwise create manually
```

Set at least:

```bash
OPENAI_API_KEY="sk-..."
PINECONE_API_KEY="pc-..."
PINECONE_INDEX="your-index-name"
```

> The Python service loads this `.env` automatically via `pydantic-settings` and `python-dotenv`.

### 3. Install dependencies

From the repo root:

```bash
cd services/voice-python
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

### 4. Run the voice service

From `services/voice-python` with the virtualenv activated:

```bash
uvicorn app.main:app --reload --port 8001
```

This starts the FastAPI app at `http://localhost:8001` with:

- WebSocket: `ws://localhost:8001/ws`
- Ingest API: `POST http://localhost:8001/ingest`
- Health check: `GET http://localhost:8001/health`
- (optional) Static mounting of `apps/web` if path resolution succeeds

### 5. Open the web UI

Option 1 – via FastAPI (if mount works):

- Navigate to `http://localhost:8001/apps/web/mic-test.html`

Option 2 – open file directly:

- Open `apps/web/mic.html` in your browser
- The page will still connect back to `ws://localhost:8001/ws` and `http://localhost:8001/ingest`

---

## Basic Workflow

1. **Index knowledge**
   - In the "Knowledge Base" panel, choose a `.txt` / `.md` / document file
   - Click **Upload & Index**
   - The file is sent to `/ingest`, chunked, embedded, and stored in Pinecone

2. **Have a voice conversation**
   - Click **Start Mic**
   - Speak; audio is streamed over WebSocket and transcribed with Whisper
   - Click **Stop** to end your turn
   - The server:
     - Cleans the transcript
     - Runs the LangGraph RAG agent (retrieve → answer)
     - Streams text tokens followed by a TTS audio response

3. **Multi-turn chat**
   - The WebSocket stays open across turns
   - The agent tracks a short chat history (user + assistant messages) to keep context

---

## Development Notes

- The project is **build-in-public** – major milestones and technical details live in `CHANGELOG.md`.
- The current focus is the **Python voice service + web mic client**; Go orchestration will come later.
- Error handling, logging, and heuristics (e.g., transcript cleaning, junk filters) are tuned for iterating quickly; expect them to evolve.

Contributions, issues, and ideas are welcome. If you’re reading this on GitHub, feel free to open an issue with feedback or feature requests.