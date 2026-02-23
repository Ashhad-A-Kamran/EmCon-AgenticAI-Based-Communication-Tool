# test_ws_client.py
import asyncio
import websockets
import json

async def test_ws():
    uri = "ws://127.0.0.1:9000/gmail/ws/mcp"  # adjust port if needed
    async with websockets.connect(uri) as websocket:
        print("✅ Connected to backend WebSocket")

        # Receive welcome message
        msg = await websocket.recv()
        print("📩 From server:", msg)

        # Send a test message
        test_message = {"action": "test", "content": "Hello Backend!"}
        await websocket.send(json.dumps(test_message))
        print("📤 Sent:", test_message)

        # Receive echo
        response = await websocket.recv()
        print("📩 Response:", response)

        # Keep listening for broadcast messages (from /process-gmail)
        print("🔄 Waiting for broadcast (Ctrl+C to exit)...")
        while True:
            broadcast = await websocket.recv()
            print("📢 Broadcast:", broadcast)

if __name__ == "__main__":
    asyncio.run(test_ws())
