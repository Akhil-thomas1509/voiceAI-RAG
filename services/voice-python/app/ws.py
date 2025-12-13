from fastapi import WebSocket, WebSocketDisconnect


async def websocket_handler(ws: WebSocket):
    await ws.accept()
    print("client connected")

    try:
        while True:
            message = await ws.receive()

            # Handle disconnect explicitly
            if message["type"] == "websocket.disconnect":
                print("client requested disconnect")
                break

            if message.get("bytes") is not None:
                audio_bytes = message["bytes"]
                print(f"received audio chunk: {len(audio_bytes)} bytes")
                await ws.send_text(f"ack {len(audio_bytes)}")

            elif message.get("text") is not None:
                text = message["text"]
                print(f"received text: {text}")
                await ws.send_text(f"echo: {text}")

    except WebSocketDisconnect:
        print("client disconnected (exception)")

    finally:
        print("websocket closed cleanly")