import asyncio
import websockets
import json
import os

# Luis, standalone diagnostic to bypass backend logic and see the RAW STREAM
async def diag_raw_stream():
    url = "wss://stream.aisstream.io/v0/stream"
    # Using the Master Key from .env
    api_key = "de0db55c65d3bb187ed6c3414d7e8abc15e8686d"
    
    print(f"Connecting to {url} with key {api_key[:5]}...")
    try:
        async with websockets.connect(url) as websocket:
            subscribe_msg = {
                "APIKey": api_key,
                "BoundingBoxes": [[[10.0, -76.0], [11.0, -74.0]]], # Focused on CTG/BAQ
            }
            await websocket.send(json.dumps(subscribe_msg))
            print("Subscription sent. Monitoring for 30s...")
            
            async def listen():
                count = 0
                while count < 10:
                    raw = await websocket.recv()
                    msg = json.loads(raw)
                    print(f"MSG {count+1}: {raw[:150]}")
                    count += 1
            
            await asyncio.wait_for(listen(), timeout=30)
            
    except asyncio.TimeoutError:
        print("Timeout reached (30s). No data received?")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(diag_raw_stream())
