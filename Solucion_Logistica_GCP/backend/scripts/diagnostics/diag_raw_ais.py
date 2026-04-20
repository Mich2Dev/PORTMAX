import os
import json
import asyncio
import websockets
from dotenv import load_dotenv

async def check_raw_stream():
    load_dotenv()
    api_key = os.getenv("AIS_API_KEY", "MISSING")
    ws_url = "wss://stream.aisstream.io/v0/stream"
    
    print(f"--- [AIS DEBUG] --- API_KEY: {api_key[:10]}...")
    
    try:
        print(f"Abriendo conexión a {ws_url}...")
        async with websockets.connect(ws_url, timeout=10) as websocket:
            print("Conexión Establecida (Handshake OK).")
            # Suscripción total a Colombia
            subscribe_msg = {
                "APIKey": api_key,
                "BoundingBoxes": [[ [1.0, -80.0], [13.0, -71.0] ]]
            }
            await websocket.send(json.dumps(subscribe_msg))
            print("Mensaje de Suscripción Enviado. Escuchando...")

            while True:
                try:
                    # Timeout de 30s por si no hay naves
                    raw_msg = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                    msg = json.loads(raw_msg)
                    metadata = msg.get("MetaData", {})
                    ship = metadata.get("ShipName", "N/A")
                    print(f"[RECV] SHIP: {ship} | LAT: {metadata.get('latitude')} | LON: {metadata.get('longitude')}")
                except asyncio.TimeoutError:
                    print("TIMEOUT: No se recibieron naves en 30 segundos. Quizás la suscripción está vacía o la Key es inválida.")
                    break

    except Exception as e:
        print(f"FAULO DE CONEXIÓN: {e}")

if __name__ == "__main__":
    asyncio.run(check_raw_stream())
