from fastapi import FastAPI, WebSocket, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from app.ws import websocket_handler
from app.config import settings
from app.ingest import ingest_text
from app.retrieve import retrieve_context
from app.answer import answer_with_context
from app.agents import agent
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files from apps/web directory
# Calculate path relative to this file's location
web_dir = Path(__file__).parent.parent.parent.parent / "apps" / "web"
if web_dir.exists():
    app.mount("/apps/web", StaticFiles(directory=str(web_dir)), name="static")

@app.get("/health")
def health():
    return {"status": "ok"}

# Route to serve mic.html as mic-test.html for convenience
@app.get("/apps/web/mic-test.html")
async def mic_test():
    mic_file = web_dir / "mic.html"
    if mic_file.exists():
        return FileResponse(str(mic_file))
    return {"error": "File not found"}, 404

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await websocket_handler(ws)

def decode_text_with_fallback(content: bytes) -> str:
    """Try to decode text with multiple encodings, with fallback to error handling."""
    # List of encodings to try, in order of preference
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]
    
    # Try each encoding
    for encoding in encodings:
        try:
            return content.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    
    # If all encodings fail, try with error handling (replace invalid chars)
    try:
        return content.decode("utf-8", errors="replace")
    except Exception:
        # Last resort: decode as latin-1 (never fails, but may produce wrong chars)
        return content.decode("latin-1", errors="replace")


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text = decode_text_with_fallback(content)

        count = ingest_text(text, source=file.filename or "unknown")
        return {"chunks_ingested": count, "status": "success"}
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Ingest error: {error_details}")
        return {"error": str(e), "status": "error"}, 500

@app.post("/retrieve")
async def retrieve(query: str):
    context = retrieve_context(query)
    return {"context": context}

@app.post("/answer")
async def answer(query: str):
    answer = answer_with_context(query)
    return {"answer": answer}

@app.post("/agent-answer")
async def agent_answer(query: str):
    result = agent.invoke({"user_input": query})
    return {"answer": result["answer"]}      