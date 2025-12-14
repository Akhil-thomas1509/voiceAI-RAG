from fastapi import WebSocket, WebSocketDisconnect
import numpy as np
import tempfile
import soundfile as sf
from openai import OpenAI
from app.config import settings
import os
from dotenv import load_dotenv
from pathlib import Path
import json

# Load .env file from services/voice-python directory
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Get API key from settings (which loads from .env) or environment variable
OPENAI_API_KEY = settings.openai_api_key or os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise RuntimeError(
        f"OPENAI_API_KEY is not set. Please set it in {env_path} or as an environment variable."
    )

client = OpenAI(api_key=OPENAI_API_KEY)


async def websocket_handler(ws: WebSocket):
    await ws.accept()
    print("client connected")

    # Immediate smoke-test message so the browser UI can prove it receives WS text frames
    try:
        await ws.send_text("[server] connected")
    except Exception as e:
        print("failed to send connect banner:", repr(e))

    audio_buffer = []
    sample_rate = 44100  # browser default
    stop_requested = False

    conversation = [
        {
            "role": "system",
            "content": "You are a helpful, concise conversational assistant. Respond clearly and briefly."
        }
    ]

    try:
        while True:
            # Check if stop was requested before receiving next message
            if stop_requested:
                print("stop requested, closing connection")
                break

            message = await ws.receive()

            if message["type"] == "websocket.disconnect":
                print("client requested disconnect")
                break

            # Handle text messages (including STOP)
            if message.get("text") is not None:
                user_text = message["text"].strip()
                if user_text:
                    # Check for STOP message
                    try:
                        payload = json.loads(user_text)
                        if isinstance(payload, dict) and payload.get("type") == "STOP":
                            print("client requested stop via STOP message")
                            stop_requested = True
                            try:
                                await ws.send_text("[server] stopping")
                            except:
                                pass
                            break
                    except (json.JSONDecodeError, ValueError):
                        # Not JSON STOP message, treat as regular text message
                        if stop_requested:
                            break
                        
                        print("user (text):", user_text)
                        try:
                            await ws.send_text(f"USER: {user_text}")
                        except Exception as e:
                            print("failed to send USER message (text):", repr(e))

                        conversation.append({
                            "role": "user",
                            "content": user_text,
                        })

                        response = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=conversation,
                        )

                        assistant_text = response.choices[0].message.content.strip()

                        print("assistant:", assistant_text)
                        if assistant_text:
                            try:
                                await ws.send_text(f"ASSISTANT: {assistant_text}")
                            except Exception as e:
                                print("failed to send ASSISTANT message (text):", repr(e))

                        conversation.append({
                            "role": "assistant",
                            "content": assistant_text,
                        })

            # Handle binary audio data
            elif message.get("bytes") is not None:
                if stop_requested:
                    break
                    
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

                    user_text = transcript.text.strip()

                    # ignore junk / silence transcripts
                    if len(user_text) < 3 or user_text in {".", "..", "..."}:
                        continue

                    print("user:", user_text)
                    try:
                        await ws.send_text(f"USER: {user_text}")
                    except Exception as e:
                        print("failed to send USER message:", repr(e))

                    conversation.append({
                        "role": "user",
                        "content": user_text,
                    })

                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=conversation,
                    )

                    assistant_text = response.choices[0].message.content.strip()

                    print("assistant:", assistant_text)
                    if assistant_text:
                        try:
                            await ws.send_text(f"ASSISTANT: {assistant_text}")
                        except Exception as e:
                            print("failed to send ASSISTANT message:", repr(e))

                    conversation.append({
                        "role": "assistant",
                        "content": assistant_text,
                    })

    except WebSocketDisconnect:
        print("client disconnected")

    finally:
        print("websocket closed cleanly")