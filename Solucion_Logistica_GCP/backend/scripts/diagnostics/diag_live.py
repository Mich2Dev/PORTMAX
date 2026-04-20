"""
Diagnóstico profundo — prueba múltiples métodos de conexión.
"""
import asyncio, json, time, sys
import websockets

API_KEY = "59757b437b6bf64f7bf1a2e19bb6f5a51b0389d4"
URL     = "wss://stream.aisstream.io/v0/stream"

SUB = json.dumps({
    "APIKey": API_KEY,
    "BoundingBoxes": [[[-90, -180], [90, 180]]],
    "FilterMessageTypes": ["PositionReport"]
})

print(f"websockets version: {websockets.__version__}")
print(f"Key: {API_KEY[:8]}...{API_KEY[-4:]}")
print("-" * 50)

async def method_recv():
    """Método recv() con timeout — como el backend actual."""
    print("\n[MÉTODO 1] recv() con timeout...")
    async with websockets.connect(URL) as ws:
        await ws.send(SUB)
        count = 0
        for _ in range(5):
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=3)
                data = json.loads(raw)
                if "error" in data:
                    print(f"  ERROR: {data['error']}")
                    return 0
                if data.get("MessageType") == "PositionReport":
                    count += 1
                    name = data.get("MetaData",{}).get("ShipName","?").strip()
                    print(f"  ✓ Barco: {name}")
            except asyncio.TimeoutError:
                print("  timeout...")
        return count

async def method_async_for():
    """Método async for — como el backend anterior."""
    print("\n[MÉTODO 2] async for...")
    async with websockets.connect(URL) as ws:
        await ws.send(SUB)
        count = 0
        try:
            async for raw in ws:
                data = json.loads(raw)
                if "error" in data:
                    print(f"  ERROR: {data['error']}")
                    return 0
                if data.get("MessageType") == "PositionReport":
                    count += 1
                    name = data.get("MetaData",{}).get("ShipName","?").strip()
                    print(f"  ✓ Barco: {name}")
                    if count >= 3:
                        break
        except Exception as e:
            print(f"  Exception: {e}")
        return count

async def method_legacy():
    """Método con websockets.legacy si está disponible."""
    print("\n[MÉTODO 3] websockets.legacy.client...")
    try:
        import websockets.legacy.client as legacy
        async with legacy.connect(URL) as ws:
            await ws.send(SUB)
            count = 0
            for _ in range(5):
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=3)
                    data = json.loads(raw)
                    if data.get("MessageType") == "PositionReport":
                        count += 1
                        name = data.get("MetaData",{}).get("ShipName","?").strip()
                        print(f"  ✓ Barco: {name}")
                except asyncio.TimeoutError:
                    print("  timeout...")
            return count
    except ImportError:
        print("  No disponible")
        return -1

async def main():
    r1 = await method_recv()
    print(f"  → {r1} barcos")

    r2 = await method_async_for()
    print(f"  → {r2} barcos")

    r3 = await method_legacy()
    if r3 >= 0:
        print(f"  → {r3} barcos")

    print("\n" + "="*50)
    if r1 > 0 or r2 > 0 or r3 > 0:
        best = "recv()" if r1 > 0 else ("async for" if r2 > 0 else "legacy")
        print(f"✓ FUNCIONA con método: {best}")
    else:
        print("✗ Ningún método recibe datos — problema de cuenta/IP")
        print("  Verifica en https://aisstream.io/account el estado de la key")

asyncio.run(main())
