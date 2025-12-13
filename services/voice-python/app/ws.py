from fastapi import WebSocket, WebSocketDisconnect
import numpy as np
import tempfile
import soundfile as sf
from openai import OpenAI
from app.config import settings
import os

# Initialize OpenAI client with API key from settings or environment
# OpenAI client will automatically read OPENAI_API_KEY from environment if not provided
api_key = settings.openai_api_key or os.getenv("OPENAI_API_KEY")
if api_key:
    client = OpenAI(api_key=api_key)
else:
    # Try to initialize without explicit key (will read from OPENAI_API_KEY env var)
    try:
        client = OpenAI()
    except Exception:
        client = None


async def websocket_handler(ws: WebSocket):
    await ws.accept()
    print("client connected")

    if client is None:
        await ws.send_text("Error: OPENAI_API_KEY not configured")
        await ws.close()
        return

    audio_buffer = []
    sample_rate = 44100  # browser default

    try:
        while True:
            message = await ws.receive()

            if message["type"] == "websocket.disconnect":
                print("client requested disconnect")
                break

            if message.get("bytes") is not None:
                # browser sends Float32Array
                audio_chunk = np.frombuffer(message["bytes"], dtype=np.float32)
                audio_buffer.append(audio_chunk)

                # process every ~2 seconds
                total_samples = sum(len(c) for c in audio_buffer)
                if total_samples >= sample_rate * 2:
                    audio = np.concatenate(audio_buffer)
                    audio_buffer.clear()

                    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                        sf.write(f.name, audio, sample_rate)

                        transcript = client.audio.transcriptions.create(
                            file=open(f.name, "rb"),
                            model="whisper-1",
                        )

                    text = transcript.text.strip()
                    if text:
                        print("partial transcript:", text)
                        await ws.send_text(text)

            elif message.get("text") is not None:
                print("received text:", message["text"])

    except WebSocketDisconnect:
        print("client disconnected")

    finally:
        print("websocket closed cleanly")