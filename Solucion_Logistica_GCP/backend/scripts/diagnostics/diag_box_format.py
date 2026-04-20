import asyncio
import websockets
import json
import os

# Luis, am testing the exact BoundingBox format for aisstream.io
async def test_box_format(box_format):
    url = "wss://stream.aisstream.io/v0/stream"
    api_key = "7905f32eb45a195be894cd7d48d08401348be389"
    
    try:
        async with websockets.connect(url, timeout=5) as websocket:
            subscribe_msg = {
                "APIKey": api_key,
                "BoundingBoxes": box_format,
                "FilterMessageTypes": ["PositionReport"]
            }
            await websocket.send(json.dumps(subscribe_msg))
            print(f"Testing format: {box_format}")
            raw = await asyncio.wait_for(websocket.recv(), timeout=5)
            print("Successfully received data!")
            return True
    except Exception as e:
        print(f"Failed with format {box_format}: {e}")
        return False

async def main():
    # Attempt variety of formats
    formats = [
        [[[10.0, -78.0], [12.0, -74.0]]],  # Formato Clásico
        [[10.0, -78.0], [12.0, -74.0]],    # Un solo nivel menos
        [10.0, -78.0, 12.0, -74.0]         # Lineal
    ]
    for f in formats:
        if await test_box_format(f):
            print(f"WINNING FORMAT: {f}")
            break

if __name__ == "__main__":
    asyncio.run(main())
