import asyncio
import websockets
import json

# Luis, final skeletal probe to identify protocol failure
async def skeleton():
    url = "wss://stream.aisstream.io/v0/stream"
    key = "de0db55c65d3bb187ed6c3414d7e8abc15e8686d"
    
    print(f"Connecting to {url}...")
    try:
        async with websockets.connect(url, ping_interval=20, ping_timeout=20) as websocket:
            print("Connected. Sending subscription...")
            # We use an EXTREMELY SMALL box around Barranquilla to minimize data
            msg = {
                "APIKey": key,
                "BoundingBoxes": [[[10.9, -74.9], [11.1, -74.7]]],
                "FilterMessageTypes": ["PositionReport"]
            }
            await websocket.send(json.dumps(msg))
            print("Subscription Sent. Waiting for first packet (15s limit)...")
            
            raw = await asyncio.wait_for(websocket.recv(), timeout=15)
            print(f"SUCCESS! RECEIVED: {raw[:150]}")
            
    except asyncio.TimeoutError:
        print("TIMEOUT: No data from satellite in 15 seconds. (Likely Key/Area blocked)")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(skeleton())
