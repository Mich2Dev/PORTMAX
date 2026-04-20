# ==============================================================================
# ARCHIVO: vessels.py — API ENDPOINT DE BARCOS PORT-MAS v3.0
# ==============================================================================
import math
import json
from pathlib import Path
from fastapi import APIRouter
from typing import List
from pydantic import BaseModel
from application.config_service import get_ais_mode, get_dnd_daily_usd
from infrastructure.ais.ais_service import ais_service
from infrastructure.port_data.demo_vessels import DEMO_VESSELS_DATA

# Leer radio del pentágono desde config.json
try:
    _cfg_path = Path(__file__).parent.parent.parent.parent.parent / "config.json"
    with open(_cfg_path) as _f:
        _PENTAGON_RADIUS = json.load(_f).get("MAP", {}).get("pentagon_radius_deg", 0.6)
except Exception:
    _PENTAGON_RADIUS = 0.6

PORT_PENTAGONS = {
    "BAQ": {"center": (11.10, -74.85)},
    "CTG": {"center": (10.32, -75.52)},
    "SMR": {"center": (11.24, -74.21)},
    "BUN": {"center": (3.86,  -77.08)},
    "MIA": {"center": (25.77, -80.19)},
    "RTM": {"center": (51.92,   4.48)},
    "SHA": {"center": (31.23, 121.47)},
    "SIN": {"center": (1.26,  103.82)},
}
from infrastructure.port_data.vessel_simulator import vessel_simulator

router = APIRouter(prefix="/api", tags=["vessels"])


class Vessel(BaseModel):
    id: str
    name: str
    mmsi: str
    lat: float
    lon: float
    speed: float
    course: float
    dnd_risk_score: float
    dnd_daily_potential: float
    dnd_monthly_potential: float
    active_agent: str
    status: str
    source: str
    port_node: str


def _calc_risk(rv) -> float:
    """
    Lógica de riesgo RAD multi-variable:
    - Holding pattern (SOG < 0.5 kn) → riesgo alto
    - Velocidad muy baja pero no cero (0.5-2 kn) → riesgo medio
    - En zona portuaria colombiana → multiplicador adicional
    - Barco sin nombre → señal de anomalía
    """
    risk = 0.0

    # Variable 1: velocidad (principal indicador de DnD)
    sog = rv.sog
    if sog < 0.5:
        risk += 0.55   # holding pattern — acumulando multa
    elif sog < 2.0:
        risk += 0.30   # movimiento muy lento — posible espera
    elif sog < 5.0:
        risk += 0.10   # velocidad baja — maniobra o fondeo
    else:
        risk += 0.05   # en tránsito normal

    # Variable 2: zona portuaria colombiana → mayor exposición DnD
    if rv.port_node in ("BAQ", "CTG", "SMR", "BUN"):
        risk += 0.20
    elif rv.port_node in ("CARIBE_CO", "PACIFICO_CO"):
        risk += 0.10

    # Variable 3: barco sin nombre → anomalía AIS
    if rv.name.startswith("AIS-"):
        risk += 0.10

    # Variable 4: rumbo errático (COG = 0 con SOG > 0 → posible deriva)
    if rv.cog == 0.0 and rv.sog > 0.5:
        risk += 0.05

    return round(min(risk, 1.0), 2)


def _build_vessel(rv) -> Vessel:
    risk   = _calc_risk(rv)
    status = "RED" if risk > 0.65 else ("YELLOW" if risk > 0.35 else "GREEN")
    return Vessel(
        id=str(rv.mmsi), name=rv.name, mmsi=str(rv.mmsi),
        lat=rv.lat, lon=rv.lon, speed=rv.sog, course=rv.cog,
        dnd_risk_score=risk,
        dnd_daily_potential=get_dnd_daily_usd(risk),
        dnd_monthly_potential=get_dnd_daily_usd(risk) * 30,
        active_agent="RAD" if risk > 0.65 else ("HIL" if risk > 0.35 else "SAE"),
        status=status, source="SAT", port_node=rv.port_node
    )


def _filter_vessels_by_port(vessels: List[Vessel], port_code: str) -> List[Vessel]:
    """Filtra barcos en puerto o en camino al puerto (< 200km + rumbo ±45°)."""
    if port_code not in PORT_PENTAGONS:
        return vessels

    port_lat, port_lon = PORT_PENTAGONS[port_code]["center"]
    radius_deg = _PENTAGON_RADIUS
    filtered = []

    for v in vessels:
        # 1. Barco con port_node asignado a este puerto
        if v.port_node == port_code:
            filtered.append(v)
            continue
        # 2. Dentro del radio del pentágono
        dist_deg = math.sqrt((v.lat - port_lat)**2 + (v.lon - port_lon)**2)
        if dist_deg <= radius_deg:
            filtered.append(v)
            continue
        # 3. En camino: < 200km + rumbo ±45°
        dist_km = _haversine_distance(v.lat, v.lon, port_lat, port_lon)
        if dist_km > 200:
            continue
        bearing = _calculate_bearing(v.lat, v.lon, port_lat, port_lon)
        diff = min(abs(v.course - bearing), 360 - abs(v.course - bearing))
        if diff <= 45 and v.speed > 2:
            filtered.append(v)

    return filtered


def _haversine_distance(lat1, lon1, lat2, lon2) -> float:
    """Distancia en km entre dos puntos"""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


def _calculate_bearing(lat1, lon1, lat2, lon2) -> float:
    """Bearing en grados desde punto 1 a punto 2"""
    dlon = math.radians(lon2 - lon1)
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    y = math.sin(dlon) * math.cos(lat2_rad)
    x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon)
    bearing = math.atan2(y, x) * 180 / math.pi
    return (bearing + 360) % 360


@router.get("/vessels", response_model=List[Vessel])
async def get_vessels(port_filter: str = None):
    """
    Retorna barcos filtrados por puerto.
    - port_filter=None o "WORLD": todos los barcos
    - port_filter="BAQ": solo barcos EN puerto BAQ + EN CAMINO a BAQ
    """
    if get_ais_mode() == "live":
        live_vessels = ais_service.get_active_vessels()
        if live_vessels:
            vessels = [_build_vessel(rv) for rv in live_vessels]
            
            # Aplicar filtro de puerto si se especifica
            if port_filter and port_filter != "WORLD":
                vessels = _filter_vessels_by_port(vessels, port_filter)
            
            return vessels
        return []
    
    # Modo DEMO: usar simulador si está habilitado
    import json
    from pathlib import Path
    config_path = Path(__file__).parent.parent.parent.parent.parent / "config.json"
    try:
        with open(config_path) as f:
            config = json.load(f)
            demo_config = config.get("DEMO_VESSELS", {})
            simulation_enabled = demo_config.get("enable_movement_simulation", False)
    except:
        simulation_enabled = False
    
    if simulation_enabled:
        # Retornar barcos con posiciones actualizadas del simulador
        # Filtrar solo campos del modelo Vessel para evitar errores de Pydantic
        vessel_fields = {f for f in Vessel.model_fields}
        vessels = []
        for v in vessel_simulator.get_vessels():
            try:
                vessels.append(Vessel(**{k: val for k, val in v.items() if k in vessel_fields}))
            except Exception:
                pass
    else:
        # Retornar barcos estáticos
        vessels = [Vessel(**v) for v in DEMO_VESSELS_DATA]
    
    # Aplicar filtro de puerto si se especifica (tanto en DEMO como en LIVE)
    if port_filter and port_filter != "WORLD":
        vessels = _filter_vessels_by_port(vessels, port_filter)
    
    return vessels


@router.get("/vessels/trails")
async def get_vessel_trails(port_node: str = None):
    """
    Devuelve trayectorias GeoJSON de barcos.
    Si port_node se especifica (ej: BAQ, CTG), filtra solo barcos de esa zona.
    """
    vessels = ais_service.get_active_vessels()

    # Filtrar por zona si se especifica
    if port_node:
        mmsi_in_zone = [v.mmsi for v in vessels if v.port_node == port_node]
    else:
        # Sin filtro: solo barcos en zonas colombianas (no GLOBAL)
        mmsi_in_zone = [v.mmsi for v in vessels if v.port_node != "GLOBAL"]

    trails = ais_service.get_trails(mmsi_in_zone)

    # Construir GeoJSON LineString por barco
    features = []
    for mmsi, points in trails.items():
        if len(points) < 2:
            continue
        
        # Filtrar puntos: solo mantener si distancia entre consecutivos < 50km
        filtered_points = [points[0]]
        for i in range(1, len(points)):
            prev_lon, prev_lat = filtered_points[-1]
            curr_lon, curr_lat = points[i]
            dist_km = _haversine_distance(prev_lat, prev_lon, curr_lat, curr_lon)
            if dist_km < 50:  # Solo líneas < 50km entre puntos
                filtered_points.append(points[i])
        
        if len(filtered_points) < 2:
            continue
            
        vessel = ais_service.vessels.get(mmsi)
        name   = vessel.name if vessel else f"AIS-{mmsi}"
        node   = vessel.port_node if vessel else "?"
        sog    = vessel.sog if vessel else 0

        features.append({
            "type": "Feature",
            "properties": {
                "mmsi":      mmsi,
                "name":      name,
                "port_node": node,
                "sog":       sog,
                "points":    len(filtered_points),
            },
            "geometry": {
                "type":        "LineString",
                "coordinates": filtered_points,
            }
        })

    return {
        "type":     "FeatureCollection",
        "features": features,
        "meta":     {"total": len(features), "zone": port_node or "colombia"}
    }


@router.get("/vessels/status")
async def get_vessels_status():
    """Estado del stream AIS para diagnóstico desde el frontend."""
    return {
        "mode":      get_ais_mode(),
        "ais":       ais_service.status,
        "has_data":  len(ais_service.vessels) > 0,
    }
