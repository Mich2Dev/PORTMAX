# ==============================================================================
# ARCHIVO: config.py — API ENDPOINT DE CONFIGURACIÓN PORT-MAS v3.0
# CONTIENE: ROUTERS FASTAPI PARA CONSULTAR Y CAMBIAR EL MODO AIS (LIVE/DEMO)
# SIRVE PARA: PERMITIR AL FRONTEND ALTERNAR ENTRE DATOS REALES Y DATOS DE DEMOSTRACIÓN
# ==============================================================================
from fastapi import APIRouter, HTTPException, Depends
from application.config_service import (
    get_ais_mode, get_dnd_config, set_ais_mode, _load,
    get_autonomy_level, set_autonomy_level, AUTONOMY_LABELS
)
from infrastructure.ais.ais_service import ais_service
from presentation.api.auth import require_operator

router = APIRouter(prefix="/api", tags=["config"])


@router.get("/mode")
async def get_mode():
    return {"mode": get_ais_mode()}


@router.post("/mode")
async def update_mode(body: dict, _: str = Depends(require_operator)):
    new_mode = body.get("mode", "demo")
    if new_mode not in ("live", "demo"):
        raise HTTPException(status_code=400, detail="Modo inválido. Usa 'live' o 'demo'")
    try:
        set_ais_mode(new_mode)
        if new_mode == "live" and not ais_service.is_running:
            ais_service.start()
        return {"mode": new_mode, "status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/config")
async def get_config():
    return {
        "mode": get_ais_mode(),
        "dnd_rate": get_dnd_config(),
        "map": _load().get("MAP", {"pentagon_radius_deg": 0.6}),
        "autonomy_level": get_autonomy_level(),
        "autonomy_label": AUTONOMY_LABELS.get(get_autonomy_level(), ""),
    }


@router.get("/autonomy")
async def get_autonomy():
    level = get_autonomy_level()
    return {
        "level": level,
        "label": AUTONOMY_LABELS[level],
        "all_levels": AUTONOMY_LABELS,
    }


@router.post("/autonomy")
async def set_autonomy(body: dict, _: str = Depends(require_operator)):
    level = body.get("level")
    if level is None:
        raise HTTPException(status_code=400, detail="Falta el campo 'level'")
    try:
        set_autonomy_level(int(level))
        return {"level": int(level), "label": AUTONOMY_LABELS[int(level)], "status": "ok"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
