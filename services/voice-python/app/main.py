from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from app.ws import websocket_handler
from app.config import settings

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