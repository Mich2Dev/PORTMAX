import os
import json
import asyncio
import websockets
from dotenv import load_dotenv

async def check_raw_stream():
    load_dotenv()
    api_key = os.getenv("AIS_API_KEY", "MISSING")
    ws_url = "wss://stream.aisstream.io/v0/stream"
    
    print(f"--- [AIS GLOBAL AUDIT] --- API_KEY: {api_key[:10]}...")
    
    try:
        print(f"Connecting to {ws_url}...")
        async with websockets.connect(ws_url) as websocket:
            print("Connected. Authenticating...")
            # Suscripción GLOBAL (Todo el planeta)
            subscribe_msg = {
                "APIKey": api_key,
                "BoundingBoxes": [[ [-90.0, -180.0], [90.0, 180.0] ]]
            }
            await websocket.send(json.dumps(subscribe_msg))
            print("Global Subscription Sent. Listening for 10s...")

            # Escuchar 10 segundos
            end_time = asyncio.get_event_loop().time() + 10
            vessels_found = 0
            
            while asyncio.get_event_loop().time() < end_time:
                try:
                    raw_msg = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                    msg = json.loads(raw_msg)
                    metadata = msg.get("MetaData", {})
                    ship = metadata.get("ShipName", "N/A")
                    print(f"[LIVE] {ship} @ ({metadata.get('latitude')}, {metadata.get('longitude')})")
                    vessels_found += 1
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    print(f"Error RECV: {e}")
                    break
            
            print(f"Auditoría terminada. Naves detectadas: {vessels_found}")

    except Exception as e:
        print(f"CONNECTION FAILED: {e}")

if __name__ == "__main__":
    asyncio.run(check_raw_stream())
