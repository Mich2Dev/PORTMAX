# ==============================================================================
# ARCHIVO: ais_service.py — SERVICIO DE STREAM AIS EN TIEMPO REAL PORT-MAS v3.0
# CONTIENE: CLIENTE WEBSOCKET PARA AISSTREAM.IO CON BACKOFF ANTI-429
# ==============================================================================
import asyncio
import json
import logging
import os
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import websockets
import websockets.exceptions
from pydantic import BaseModel
from shapely.geometry import Point, Polygon

from collections import deque
from typing import Dict, List, Deque, Tuple

logger = logging.getLogger(__name__)

CONFIG_PATH = Path(__file__).parent.parent.parent.parent.parent / "config.json"

# Máximo de puntos de historial por barco
TRAIL_MAX_POINTS = 30

COLOMBIA_PORTS = {
    "BAQ": Polygon([(-75.300, 11.600), (-74.400, 11.600), (-74.400, 10.850), (-75.300, 10.850)]),
    "CTG": Polygon([(-76.100, 10.750), (-75.300, 10.750), (-75.300, 10.100), (-76.100, 10.100)]),
    "SMR": Polygon([(-74.450, 11.450), (-74.050, 11.450), (-74.050, 11.000), (-74.450, 11.000)]),
    "BUN": Polygon([(-77.150, 3.820), (-77.100, 3.800), (-77.020, 3.830), (-77.020, 3.900), (-77.100, 3.920), (-77.150, 3.840)])
}


class AISVessel(BaseModel):
    mmsi: int
    name: str
    lat: float
    lon: float
    sog: float
    cog: float
    type: str
    port_node: str
    last_updated: datetime


class AISService:
    def __init__(self):
        self.ws_url     = "wss://stream.aisstream.io/v0/stream"
        self.vessels:   Dict[int, AISVessel] = {}
        self.trails:    Dict[int, Deque[Tuple[float, float]]] = {}  # mmsi → deque de (lon, lat)
        self.is_running = False
        self.connected  = False
        self._loop      = None
        self._thread    = None

    def _get_api_key(self) -> str:
        try:
            with open(CONFIG_PATH) as f:
                key = json.load(f).get("AIS_API_KEY", "")
                if key:
                    return key
        except Exception:
            pass
        return os.getenv("AIS_API_KEY", "")

    def _get_port_node(self, lat: float, lon: float) -> str:
        """
        Clasifica la ubicación del barco según zonas portuarias mundiales.
        """
        point = Point(lon, lat)
        
        # Puertos colombianos específicos
        for port_code, polygon in COLOMBIA_PORTS.items():
            if polygon.contains(point):
                return port_code
        
        # Zonas portuarias por región
        
        # === AMÉRICA ===
        # Colombia - zonas generales
        if 8.0 <= lat <= 13.0 and -78.0 <= lon <= -71.0:
            return "CARIBE_CO"
        if 1.0 <= lat <= 7.0 and -80.0 <= lon <= -75.0:
            return "PACIFICO_CO"
        
        # Estados Unidos - Costa Este
        if 25.0 <= lat <= 45.0 and -85.0 <= lon <= -65.0:
            return "USA_SE"  # Southeast (Miami, Savannah, Charleston)
        if 40.0 <= lat <= 45.0 and -75.0 <= lon <= -70.0:
            return "USA_NE"  # Northeast (New York, Boston)
        
        # Estados Unidos - Costa Oeste
        if 32.0 <= lat <= 50.0 and -125.0 <= lon <= -115.0:
            return "USA_SW"  # Southwest (Los Angeles, Long Beach, Seattle)
        
        # México y Golfo de México
        if 18.0 <= lat <= 30.0 and -100.0 <= lon <= -80.0:
            return "GULF_MX"  # Golfo de México
        
        # === EUROPA ===
        # Europa del Norte (Rotterdam, Hamburg, Antwerp)
        if 50.0 <= lat <= 60.0 and -5.0 <= lon <= 15.0:
            return "EUR_N"
        
        # Mediterráneo (España, Italia, Grecia)
        if 35.0 <= lat <= 45.0 and -10.0 <= lon <= 35.0:
            return "MED"
        
        # Reino Unido e Irlanda
        if 50.0 <= lat <= 60.0 and -10.0 <= lon <= 2.0:
            return "UK_IE"
        
        # === ASIA-PACÍFICO ===
        # China (Shanghai, Ningbo, Shenzhen)
        if 20.0 <= lat <= 40.0 and 100.0 <= lon <= 125.0:
            return "CHN"
        
        # Singapur y Malasia
        if 1.0 <= lat <= 7.0 and 100.0 <= lon <= 110.0:
            return "SGP_MY"
        
        # Japón y Corea
        if 30.0 <= lat <= 45.0 and 125.0 <= lon <= 145.0:
            return "JPN_KR"
        
        # === MEDIO ORIENTE ===
        # Golfo Pérsico (UAE, Qatar, Kuwait)
        if 24.0 <= lat <= 30.0 and 48.0 <= lon <= 58.0:
            return "GULF_PE"
        
        # === OTROS ===
        # Canal de Panamá
        if 7.0 <= lat <= 10.0 and -82.0 <= lon <= -78.0:
            return "PANAMA"
        
        # Canal de Suez
        if 29.0 <= lat <= 32.0 and 32.0 <= lon <= 35.0:
            return "SUEZ"
        
        return "GLOBAL"

    async def _listen(self):
        # Espera inicial para evitar throttle en arranque
        await asyncio.sleep(5)
        retry_delay = 60  # empezar con 60s entre reconexiones
        while self.is_running:
            self.connected = False
            try:
                print("--- [SAT] --- Conectando a AISStream...", flush=True)
                async with websockets.connect(self.ws_url) as ws:
                    self.connected = True
                    retry_delay = 30  # reset al conectar bien

                    await ws.send(json.dumps({
                        "APIKey": self._get_api_key(),
                        "BoundingBoxes": [[[-180, -90], [180, 90]]],
                        "FilterMessageTypes": ["PositionReport"]
                    }))
                    print(f"--- [SAT] --- Suscrito con API key: {self._get_api_key()[:20]}... Recibiendo barcos...", flush=True)

                    # Usar recv() con timeout en lugar de async for
                    # (websockets 16 tiene comportamiento distinto con el iterador)
                    msg_count = 0
                    while self.is_running:
                        try:
                            raw = await asyncio.wait_for(ws.recv(), timeout=5)
                            msg_count += 1
                            if msg_count == 1:
                                print(f"--- [SAT] --- Primer mensaje recibido!", flush=True)
                        except asyncio.TimeoutError:
                            # Sin mensajes en 5s — enviar ping manual para mantener vivo
                            print(f"--- [SAT] --- Sin mensajes en 5s. Enviando ping...", flush=True)
                            try:
                                await ws.ping()
                            except Exception:
                                break
                            continue

                        try:
                            msg = json.loads(raw)
                            if "error" in msg:
                                print(f"--- [SAT-ERROR] --- {msg['error']}", flush=True)
                                break
                            if msg.get("MessageType") != "PositionReport":
                                continue

                            ais  = msg["Message"]["PositionReport"]
                            meta = msg.get("MetaData", {})
                            mmsi = meta.get("MMSI")
                            if not mmsi:
                                continue

                            lat = float(ais.get("Latitude", 0))
                            lon = float(ais.get("Longitude", 0))
                            sog = float(ais.get("Sog", 0))
                            cog = float(ais.get("Cog", 0))
                            tag = self._get_port_node(lat, lon)

                            ship_name = meta.get("ShipName", "").strip() or f"AIS-{mmsi}"
                            existing  = self.vessels.get(mmsi)
                            if existing and existing.name and ship_name.startswith("AIS-"):
                                ship_name = existing.name

                            self.vessels[mmsi] = AISVessel(
                                mmsi=mmsi, name=ship_name,
                                lat=lat, lon=lon, sog=sog, cog=cog,
                                type="cargo", port_node=tag,
                                last_updated=datetime.now(timezone.utc)
                            )

                            # Solo guardar historial para barcos en zonas portuarias activas
                            if self._is_in_active_port_region(lat, lon):
                                if mmsi not in self.trails:
                                    self.trails[mmsi] = deque(maxlen=TRAIL_MAX_POINTS)
                                trail = self.trails[mmsi]
                                if not trail or abs(lon - trail[-1][0]) > 0.001 or abs(lat - trail[-1][1]) > 0.001:
                                    trail.append((lon, lat))

                            total = len(self.vessels)
                            if total % 200 == 0:
                                # Throttle: solo log cada 30 segundos
                                now = time.time()
                                if not hasattr(self, '_last_log_time') or (now - self._last_log_time) > 30:
                                    self._last_log_time = now
                                    active_regions = sum(1 for v in self.vessels.values() if v.port_node != "GLOBAL")
                                    # Limpiar trails de barcos que ya no están en zonas portuarias activas
                                    self._cleanup_distant_trails()
                                    print(f"--- [SAT] --- {total} barcos | {active_regions} en zonas portuarias | {len(self.trails)} con historial", flush=True)

                        except Exception as e:
                            print(f"--- [SAT-ERROR] --- Error procesando mensaje: {type(e).__name__}: {e}", flush=True)
                            logger.error(f"Error procesando mensaje: {e}", exc_info=True)

            except websockets.exceptions.InvalidStatus as e:
                self.connected = False
                # 429 = rate limit — esperar mucho más
                wait = 300 if "429" in str(e) else retry_delay
                print(f"--- [SAT] --- HTTP {e} — esperando {wait}s...", flush=True)
                await asyncio.sleep(wait)
                retry_delay = min(retry_delay * 2, 600)

            except (websockets.exceptions.ConnectionClosed,
                    websockets.exceptions.WebSocketException,
                    OSError) as e:
                self.connected = False
                print(f"--- [SAT] --- Conexion cerrada: {e}. Reconectando en {retry_delay}s...", flush=True)
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 300)

            except Exception as e:
                self.connected = False
                print(f"--- [SAT] --- Error: {e}. Reconectando en {retry_delay}s...", flush=True)
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 300)

    def _run_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._listen())

    def start(self):
        if not self.is_running:
            self.is_running = True
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()
            print("--- [SISTEMA] --- Worker AIS iniciado.", flush=True)

    def stop(self):
        self.is_running = False
        self.connected  = False
        if self._loop:
            self._loop.call_soon_threadsafe(self._loop.stop)

    def get_active_vessels(self) -> List[AISVessel]:
        return list(self.vessels.values())

    def get_trails(self, mmsi_list: List[int] = None) -> Dict[int, List[Tuple[float, float]]]:
        """Devuelve el historial de posiciones. Si mmsi_list es None, devuelve todos."""
        if mmsi_list:
            return {mmsi: list(self.trails[mmsi]) for mmsi in mmsi_list if mmsi in self.trails}
        return {mmsi: list(trail) for mmsi, trail in self.trails.items() if len(trail) >= 2}
    
    def get_predicted_route(self, mmsi: int) -> Optional[List[Tuple[float, float]]]:
        """
        Predice la ruta del barco hacia el puerto más cercano.
        Retorna None si la predicción no es confiable.
        CRITERIOS ESTRICTOS para evitar líneas confusas en LIVE mode.
        """
        vessel = self.vessels.get(mmsi)
        if not vessel:
            return None
        
        # FILTRO 1: Solo barcos navegando activamente (> 2 kn)
        if vessel.sog < 2.0:
            return None
        
        # FILTRO 2: Solo barcos en zonas portuarias activas (no GLOBAL)
        if vessel.port_node == "GLOBAL":
            return None
        
        # FILTRO 3: Verificar que tiene historial de movimiento consistente
        trail = self.trails.get(mmsi, [])
        if len(trail) < 3:  # Necesita al menos 3 puntos para evaluar consistencia
            return None
        
        # FILTRO 4: Verificar que el movimiento es consistente (no errático)
        recent_points = list(trail)[-3:]  # Últimos 3 puntos
        distances = []
        for i in range(1, len(recent_points)):
            p1, p2 = recent_points[i-1], recent_points[i]
            dist = ((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)**0.5
            distances.append(dist)
        
        # Si el movimiento es muy errático (distancias muy variables), no predecir
        if len(distances) >= 2:
            avg_dist = sum(distances) / len(distances)
            if avg_dist > 0.01:  # Movimiento muy rápido/errático
                return None
        
        # Determinar puerto objetivo basado en la zona actual
        target_port = None
        target_lat = None
        target_lon = None
        
        # Para puertos colombianos, usar la lógica existente
        if vessel.port_node in COLOMBIA_PORTS:
            target_port = vessel.port_node
            port_polygon = COLOMBIA_PORTS[target_port]
            port_center = port_polygon.centroid
            target_lat = port_center.y
            target_lon = port_center.x
        elif vessel.port_node in ("CARIBE_CO", "PACIFICO_CO"):
            # En zona general colombiana, encontrar puerto más cercano
            min_dist = float('inf')
            for port_code, polygon in COLOMBIA_PORTS.items():
                center = polygon.centroid
                dist = ((vessel.lat - center.y)**2 + (vessel.lon - center.x)**2)**0.5
                if dist < min_dist:
                    min_dist = dist
                    target_port = port_code
                    target_lat = center.y
                    target_lon = center.x
        else:
            # Para otros puertos del mundo, usar aproximación basada en zona
            # Esto es una simplificación - en producción se usaría una base de datos de puertos
            if vessel.port_node in ("MIA", "MIAMI", "USA_SE"):
                target_lat, target_lon = 25.775, -80.165  # Miami
            elif vessel.port_node in ("RTM", "ROTTERDAM", "NLD"):
                target_lat, target_lon = 51.905, 4.485   # Rotterdam
            elif vessel.port_node in ("SHA", "SHANGHAI", "CHN"):
                target_lat, target_lon = 31.235, 121.505 # Shanghai
            elif vessel.port_node in ("SIN", "SINGAPORE", "SGP"):
                target_lat, target_lon = 1.265, 103.825  # Singapore
            else:
                # Si no conocemos el puerto, no predecir
                return None
        
        if target_lat is None or target_lon is None:
            return None
        
        # FILTRO 5: Verificar que el rumbo apunte hacia el puerto (±30° más estricto)
        import math
        angle_to_port = math.degrees(math.atan2(
            target_lon - vessel.lon,
            target_lat - vessel.lat
        )) % 360
        
        # Diferencia angular
        angle_diff = abs(vessel.cog - angle_to_port)
        if angle_diff > 180:
            angle_diff = 360 - angle_diff
        
        # Solo mostrar predicción si el rumbo es muy consistente (±30°)
        if angle_diff > 30:
            return None
        
        # FILTRO 6: Verificar distancia razonable al puerto (no muy lejos)
        dist_to_port = ((vessel.lat - target_lat)**2 + (vessel.lon - target_lon)**2)**0.5 * 111  # km
        if dist_to_port > 200:  # Más de 200km es muy lejos para predecir
            return None
        
        # Generar ruta predicha (línea recta desde posición actual al puerto)
        return [(vessel.lon, vessel.lat), (target_lon, target_lat)]
    
    def get_all_trails_with_prediction(self) -> Dict[int, dict]:
        """
        Retorna todas las trazas de barcos con predicciones para modo LIVE.
        FILTRADO INTELIGENTE: Incluye barcos de todas las regiones con actividad portuaria.
        Formato compatible con vessel_simulator.get_all_trails()
        """
        trails = {}
        for mmsi, vessel in self.vessels.items():
            # FILTRO GEOGRÁFICO FLEXIBLE: Incluir barcos en zonas portuarias activas
            if not self._is_in_active_port_region(vessel.lat, vessel.lon):
                continue
            
            history = list(self.trails.get(mmsi, []))
            prediction = self.get_predicted_route(mmsi)
            
            # Solo incluir si hay historial o predicción confiable
            if history or prediction:
                trails[str(mmsi)] = {  # Usar string para compatibilidad
                    "history": history,
                    "prediction": prediction,
                    "vessel": {
                        "name": vessel.name,
                        "mmsi": str(mmsi),
                        "port_node": vessel.port_node,
                        "speed": vessel.sog,
                        "course": vessel.cog,
                    }
                }
        
        return trails
    
    def _is_in_active_port_region(self, lat: float, lon: float) -> bool:
        """
        Verifica si un barco está en una zona portuaria activa.
        Incluye múltiples regiones portuarias importantes del mundo.
        """
        # Región Caribe/Golfo de México (Colombia, Venezuela, México, USA)
        if 8.0 <= lat <= 30.0 and -100.0 <= lon <= -60.0:
            return True
        
        # Región Pacífico Americano (Colombia, Ecuador, Perú, Chile, USA West Coast)
        if -20.0 <= lat <= 50.0 and -130.0 <= lon <= -70.0:
            return True
        
        # Región Europa del Norte (Rotterdam, Hamburg, Antwerp)
        if 50.0 <= lat <= 60.0 and -5.0 <= lon <= 15.0:
            return True
        
        # Región Mediterráneo (España, Italia, Grecia)
        if 35.0 <= lat <= 45.0 and -10.0 <= lon <= 35.0:
            return True
        
        # Región Asia-Pacífico (China, Japón, Singapur, Corea)
        if 1.0 <= lat <= 40.0 and 100.0 <= lon <= 140.0:
            return True
        
        # Región Golfo Pérsico (UAE, Qatar, Kuwait)
        if 24.0 <= lat <= 30.0 and 48.0 <= lon <= 58.0:
            return True
        
        # Región Este de USA (New York, Miami, Savannah)
        if 25.0 <= lat <= 45.0 and -85.0 <= lon <= -65.0:
            return True
        
        # Región Oeste de USA (Los Angeles, Long Beach, Seattle)
        if 32.0 <= lat <= 50.0 and -125.0 <= lon <= -115.0:
            return True
        
        return False
    
    def _cleanup_distant_trails(self):
        """
        Limpia trails de barcos que ya no están en zonas portuarias activas.
        """
        to_remove = []
        for mmsi in self.trails.keys():
            vessel = self.vessels.get(mmsi)
            if vessel and not self._is_in_active_port_region(vessel.lat, vessel.lon):
                to_remove.append(mmsi)
        
        for mmsi in to_remove:
            del self.trails[mmsi]

    @property
    def status(self) -> dict:
        return {
            "running":   self.is_running,
            "connected": self.connected,
            "vessels":   len(self.vessels),
        }


ais_service = AISService()
