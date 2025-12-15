# Changelog

All notable changes to this project will be documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- **Pinecone vector store integration**
  - `vectorstore.py` module for Pinecone client initialization and index connection
  - Environment variable configuration for `PINECONE_API_KEY` and `PINECONE_INDEX`
  - Runtime validation for required Pinecone environment variables
  
- **Document ingestion pipeline**
  - `ingest.py` module with text chunking and embedding functionality
  - Text chunking with configurable chunk size (default: 500) and overlap (default: 100)
  - OpenAI embeddings integration using `text-embedding-3-small` model
  - Vector upsert to Pinecone with metadata (source, text content)
  - UUID-based vector ID generation for unique document chunks
  
- **Document ingestion API endpoint**
  - `POST /ingest` endpoint for uploading and processing text documents
  - File upload support with UTF-8 text decoding
  - Returns chunk count and ingestion status
  - Error handling with detailed traceback logging
  
- **Pinecone testing utilities**
  - `test_pinecone.py` script for smoke testing vector operations
  - Test vector upsert and query operations
  - Metadata inclusion in test queries
  
- **RAG (Retrieval-Augmented Generation) functionality**
  - `retrieve.py` module for semantic search and context retrieval from Pinecone
  - Query embedding using `text-embedding-3-small` model
  - Vector similarity search with configurable top_k (default: 5)
  - Context aggregation from retrieved document chunks
  - Metadata extraction from Pinecone query results
  
- **RAG answer generation**
  - `answer.py` module for generating answers using retrieved context
  - System prompt enforcing context-only responses (no hallucination)
  - GPT-4o-mini integration with low temperature (0.2) for consistent responses
  - Fallback response when no context is available
  - Context-aware question answering with retrieved knowledge
  
- **RAG API endpoints**
  - `POST /retrieve` endpoint for retrieving relevant context from vector store
  - `POST /answer` endpoint for generating answers using RAG pipeline
  - Query parameter support for both endpoints
  - JSON response format with context/answer fields
  
- **LangGraph agent orchestration**
  - `agents.py` module implementing agent workflow with StateGraph
  - TypedDict-based state management (AgentState) for type safety
  - Routing node for future intent classification (currently defaults to RAG)
  - RAG node for context retrieval
  - Answer node for response generation
  - Conditional edge routing for extensible agent workflows
  - Compiled agent graph for execution
  
- **Agent API endpoint**
  - `POST /agent-answer` endpoint for executing full agent pipeline
  - Single-query interface for complete RAG workflow
  - Returns agent state including answer
  
- **WebSocket RAG integration**
  - LangGraph agent integration into WebSocket handler
  - Deferred response pattern: answers generated after STOP/disconnect
  - Transcript accumulation during audio streaming
  - Final transcript aggregation from all audio chunks
  - JSON message protocol with typed messages (`final_transcript`, `agent_start`, `agent_token`, `agent_done`, `agent_answer`)
  - Agent invocation triggered on WebSocket close/STOP
  - Improved junk phrase filtering with configurable threshold (minimum 4 characters)
  - **Streaming agent responses**: Token-by-token streaming of agent answers for real-time UX
  - LangGraph streaming support using `agent.stream()` with `stream_mode="values"`
  - Progressive answer delivery: tokens sent as they're generated
  - Full answer aggregation and final delivery on completion
  
- **Web interface enhancements**
  - JSON message parsing for structured WebSocket communication
  - Support for typed messages: `status`, `transcript`, `final_transcript`, `agent_start`, `agent_token`, `agent_done`, `agent_answer`
  - **Real-time token streaming**: Progressive display of agent responses as tokens arrive
  - Token-by-token rendering for typing effect
  - Deferred WebSocket closure: waits for agent streaming to complete before closing
  - Enhanced logging for agent workflow stages (start, streaming, completion)
  - Improved user experience with final transcript and streaming answer display

### Changed
- **Configuration management**
  - Added `pinecone_api_key` and `pinecone_index` to Settings class
  - Extended Pydantic settings to support Pinecone configuration via `.env` file
  
- **Dependencies**
  - Added `pinecone` package for vector database operations
  - Added `openai` package (moved from implicit dependency)
  - Added `numpy` and `soundfile` for audio processing (moved from implicit dependencies)
  
- **WebSocket response behavior**
  - Changed from immediate GPT responses to deferred agent-based responses
  - Removed real-time conversation responses during audio streaming
  - Responses now generated after STOP message or WebSocket disconnect
  - Improved transcript handling with accumulation and final aggregation
  
- **Message protocol**
  - Migrated from plain text to JSON-based message protocol
  - Added message types: `final_transcript`, `agent_start`, `agent_token`, `agent_done`, `agent_answer`
  - Enhanced error handling for message parsing
  - Backward compatibility with plain text messages
  - Streaming message types for progressive response delivery
  
- **Agent execution mode**
  - Changed from batch execution (`agent.invoke()`) to streaming execution (`agent.stream()`)
  - Stream mode: `values` for state-based streaming
  - Token extraction and normalization from agent state
  - Progressive answer building during streaming

---

## [0.2.0] - 2025-01-14

### Added
- **WebSocket-based real-time audio streaming**
  - WebSocket endpoint (`/ws`) for bidirectional audio communication
  - Binary audio data transmission using Float32Array
  - Audio buffer management with 2-second processing windows
  
- **OpenAI Whisper integration**
  - Real-time speech-to-text transcription using Whisper-1 model
  - Audio chunk processing and temporary WAV file generation
  - Silence and junk transcript filtering

- **GPT-4o-mini conversational AI**
  - Chat completions API integration
  - Conversation history management with system prompts
  - Streaming response support (later changed to non-streaming for reliability)
  - User and assistant message handling

- **Web interface (`apps/web/mic.html`)**
  - Real-time voice test interface
  - Start/Stop microphone controls
  - WebSocket connection management
  - Audio context and ScriptProcessor setup
  - Real-time message display with auto-scrolling output
  - Chrome-compatible audio processing

- **Configuration management**
  - Pydantic Settings for environment variable management
  - `.env` file support for API keys
  - Environment variable fallback for `OPENAI_API_KEY`
  - Configurable app settings (app name, environment)

- **Static file serving**
  - FastAPI static file mounting for web assets
  - Route for serving `mic.html` as `mic-test.html`
  - CORS middleware configuration for cross-origin requests

- **Service runner script**
  - `run.py` script for easy service startup from any directory
  - Automatic Python path configuration
  - Uvicorn server with hot-reload support

- **Health check endpoint**
  - `/health` endpoint for service status monitoring

### Fixed
- **Indentation error in `ws.py`**
  - Resolved unexpected indent error that prevented module import

- **Pydantic v2 compatibility**
  - Migrated from deprecated `pydantic.BaseSettings` to `pydantic-settings.BaseSettings`
  - Updated to use `SettingsConfigDict` for Pydantic v2 configuration
  - Added `pydantic-settings` package to requirements

- **Module import path issues**
  - Fixed `ModuleNotFoundError: No module named 'app'` when running from root directory
  - Created `run.py` script to handle path resolution automatically
  - Updated README with correct execution instructions

- **OpenAI API key loading**
  - Fixed API key not being loaded from `.env` file
  - Added dual loading: from pydantic settings and direct environment variables
  - Improved error messages with file path information
  - Added `python-dotenv` for explicit `.env` file loading

- **WebSocket stop functionality**
  - Fixed stop button not properly disconnecting WebSocket
  - Implemented proper STOP message protocol with JSON payload
  - Added server-side STOP message handling and connection cleanup
  - Improved audio stream stopping sequence
  - Enhanced error handling and logging for stop operations
  - Fixed Chrome-specific issues with WebSocket message visibility

- **Audio processing reliability**
  - Added Chrome compatibility for audio context management
  - Implemented `ensureAudioRunning()` to handle suspended audio contexts
  - Fixed audio graph connection requirements (destination connection)
  - Improved microphone track stopping and cleanup

### Changed
- **Dependencies**
  - Added `pydantic-settings` for configuration management
  - Added `python-dotenv` for environment variable loading
  - Added `numpy` and `soundfile` for audio processing
  - Added `openai` Python SDK

- **WebSocket message handling**
  - Changed from streaming to non-streaming GPT responses for better reliability
  - Improved message type detection (text vs binary)
  - Added conversation state management per WebSocket connection

- **Error handling**
  - Enhanced error logging throughout WebSocket handler
  - Added try-catch blocks for all WebSocket send operations
  - Improved error messages for debugging

### Technical Details
- **Audio Processing**
  - Sample rate: 44100 Hz (browser default)
  - Buffer size: 4096 samples per chunk
  - Processing window: ~2 seconds of audio before transcription

- **WebSocket Protocol**
  - Binary messages: Float32Array audio data
  - Text messages: JSON STOP commands or regular text input
  - Connection lifecycle: proper accept, message handling, and cleanup

- **File Structure**
  ```
  services/voice-python/
  ├── app/
  │   ├── main.py          # FastAPI application
  │   ├── ws.py            # WebSocket handler
  │   ├── config.py        # Settings configuration
  │   └── ...
  ├── run.py               # Service runner
  └── requirements.txt     # Dependencies
  ```

---

## [0.1.0] - Initial Setup

### Added
- Project monorepo structure
- Conda environment (voice-ai) with Python 3.11
- Git initialization
- Base documentation files

### Notes
- No application code yet
- Next milestone: realtime audio streaming

---

## Future Enhancements (Planned)
- Vector store integration for RAG (Retrieval-Augmented Generation)
- Pinecone integration for semantic search
- Document ingestion pipeline
- Enhanced conversation context with retrieved knowledge
- Multi-user support
- Audio quality improvements
- Streaming transcription responses
