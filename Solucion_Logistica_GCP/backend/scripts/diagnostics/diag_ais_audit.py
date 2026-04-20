import asyncio
import websockets
import json
import os

async def diag_ais():
    url = "wss://stream.aisstream.io/v0/stream"
    api_key = os.getenv("AIS_API_KEY", "YOUR_API_KEY_HERE")
    
    async with websockets.connect(url) as websocket:
        subscribe_msg = {
            "APIKey": api_key,
            "BoundingBoxes": [[[10.0, -78.0], [12.0, -74.0]]],
            "FilterMessageTypes": ["PositionReport", "ShipStaticData"]
        }
        await websocket.send(json.dumps(subscribe_msg))
        print("Connected. Waiting for 5 messages...")
        
        for i in range(5):
            raw = await websocket.recv()
            msg = json.loads(raw)
            print(f"\n--- MSG {i+1} ---")
            print(f"Type: {msg.get('MessageType')}")
            print(f"MetaData Keys: {msg.get('MetaData', {}).keys()}")
            print(f"Location in Meta: {msg.get('MetaData', {}).get('latitude')}, {msg.get('MetaData', {}).get('longitude')}")
            # print(json.dumps(msg, indent=2))

if __name__ == "__main__":
    asyncio.run(diag_ais())
