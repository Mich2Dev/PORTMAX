# ==============================================================================
# ARCHIVO: verify_ais_stream.py — DIAGNÓSTICO DE STREAM AIS PORT-MAS v3.0
# CONTIENE: SCRIPT DE VERIFICACIÓN DE CONECTIVIDAD CON AISSTREAM.IO VÍA WEBSOCKET
# SIRVE PARA: VALIDAR QUE LA API KEY ES VÁLIDA Y QUE EL STREAM RECIBE DATOS EN VIVO
# ==============================================================================
import asyncio
import websockets
import json

API_KEY = "44e373d2701e9167e4ce8fceb9b0082f0656c232"

async def test():
    async with websockets.connect("wss://stream.aisstream.io/v0/stream") as ws:
        await ws.send(json.dumps({
            "APIKey": API_KEY,
            "BoundingBoxes": [[[-90, -180], [90, 180]]],
            "FilterMessageTypes": ["PositionReport"]
        }))
        print("Suscrito al mundo entero. Esperando 15s...")
        count = 0
        try:
            async with asyncio.timeout(15):
                async for msg_json in ws:
                    msg = json.loads(msg_json)
                    if "error" in msg:
                        print(f"ERROR: {msg['error']}")
                        break
                    count += 1
                    if count <= 3:
                        meta = msg.get("MetaData", {})
                        print(f"  #{count}: {meta.get('ShipName','?')} lat:{meta.get('latitude')} lon:{meta.get('longitude')}")
        except asyncio.TimeoutError:
            pass
        print(f"\nTotal barcos en 15s: {count}")
        return count

count = asyncio.run(test())
if count > 0:
    print(f"KEY VÁLIDA — {count} barcos detectados en 15 segundos")
    print(f"Proyección: ~{count * 4} barcos/minuto en todo el mundo")
else:
    print("KEY INVÁLIDA o sin señal")
