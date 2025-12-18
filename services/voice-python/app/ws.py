from fastapi import WebSocket, WebSocketDisconnect
import numpy as np
import tempfile
import soundfile as sf
from io import BytesIO
import re
from itertools import groupby
from openai import OpenAI
from app.agents import agent
from app.config import settings
import os
from dotenv import load_dotenv
from pathlib import Path
import json
import asyncio
JUNK_PHRASES = {
    "thanks for watching",
    "thank you for watching",
    "you",
}

def clean_transcript(text: str) -> str:
    if not text:
        return text

    # Known boilerplate / outro phrases (case-insensitive match)
    PHRASES_TO_REMOVE = [
        "thank you for watching",
        "thanks for watching",
        "subscribe to the channel",
        "ご視聴ありがとうございました",
        "チャンネル登録をお願いします",
        "チャンネル登録をお願いいたします",
        "Thanks for watching!",
        "チャンネル登録してね! ご視聴ありがとうございました"

    ]

    lines = [l.strip() for l in text.splitlines() if l.strip()]

    # Remove boilerplate lines
    filtered = []
    for line in lines:
        lower = line.lower()
        if any(p in lower for p in PHRASES_TO_REMOVE):
            continue
        filtered.append(line)

    # Collapse consecutive duplicates
    deduped = [k for k, _ in groupby(filtered)]

    # Drop ultra-short fragments
    meaningful = [
        l for l in deduped
        if len(re.sub(r"[^\w]", "", l)) >= 4
    ]

    if not meaningful:
        return text.strip()

    # Keep longest sentence (production heuristic)
    best = max(meaningful, key=len)

    return best.strip()

def is_junk(text: str) -> bool:
    t = text.lower().strip()
    return t in JUNK_PHRASES or len(t) < 4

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

    chat_history: list[dict] = []
    MAX_HISTORY_MESSAGES = 12  # last 6 turns (user+assistant pairs)

    audio_buffer = []
    sample_rate = 44100  # browser default
    stop_requested = False
    final_transcript_parts = []

    try:
        while True:
            if stop_requested:
                full_text = " ".join(final_transcript_parts).strip()
                cleaned_text = clean_transcript(full_text)
                print("[USER_FINAL raw]:", full_text)
                print("[USER_FINAL cleaned]:", cleaned_text)

                # reset the flag early so unexpected errors don't permanently wedge the session
                stop_requested = False

                # Clear the live output area on the client for token streaming
                try:
                    await ws.send_json({"type": "final_transcript", "text": cleaned_text})
                    await ws.send_json({"type": "agent_start"})
                except Exception as e:
                    print("failed to send start frames:", repr(e))

                if cleaned_text:
                    full_answer: list[str] = []
                    final_text = ""
                    try:
                        agent_input = {"user_input": cleaned_text, "chat_history": chat_history}
                        for chunk in agent.stream(agent_input, stream_mode="values"):
                            token = chunk.get("answer") if isinstance(chunk, dict) else None
                            if not token:
                                continue
                            if isinstance(token, dict):
                                token = token.get("content") or ""
                            elif not isinstance(token, str):
                                token = str(token)
                            if not token:
                                continue

                            full_answer.append(token)
                            await ws.send_json({"type": "agent_token", "text": token})

                        final_text = "".join(full_answer).strip()
                        if final_text:
                            await ws.send_json({"type": "agent_done"})
                    except Exception as e:
                        print("agent streaming failed:", repr(e))

                    # Update per-session memory
                    if cleaned_text:
                        chat_history.append({"role": "user", "content": cleaned_text})
                    if final_text:
                        chat_history.append({"role": "assistant", "content": final_text})
                    if len(chat_history) > MAX_HISTORY_MESSAGES:
                        chat_history[:] = chat_history[-MAX_HISTORY_MESSAGES:]

                    # TTS
                    if final_text:
                        try:
                            audio_response = client.audio.speech.create(
                                model="gpt-4o-mini-tts",
                                voice="alloy",
                                input=final_text,
                            )
                            audio_bytes = audio_response.read()
                            await ws.send_bytes(audio_bytes)
                            await asyncio.sleep(0.2)
                        except Exception as e:
                            print("TTS failed:", repr(e))

                # Reset per-turn buffers for the next turn
                final_transcript_parts.clear()
                audio_buffer.clear()

                # Ready for next turn
                continue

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
                            # End of turn; keep the websocket open for the next turn
                            continue
                    except (json.JSONDecodeError, ValueError):
                        # Not JSON STOP message, treat as regular text message
                        if is_junk(user_text):
                            continue

                        print("user (text):", user_text)
                        try:
                            await ws.send_text(f"USER: {user_text}")
                        except Exception as e:
                            print("failed to send USER message (text):", repr(e))


            # Handle binary audio data
            elif message.get("bytes") is not None:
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
                    if is_junk(user_text) or user_text in {".", "..", "..."}:
                        continue

                    final_transcript_parts.append(user_text)

                    print("user:", user_text)
                    try:
                        await ws.send_text(f"USER: {user_text}")
                    except Exception as e:
                        print("failed to send USER message:", repr(e))

    except WebSocketDisconnect:
        print("client disconnected")

    finally:
        print("websocket closed cleanly")