# ==============================================================================
# ARCHIVO: config_service.py — SERVICIO DE CONFIGURACIÓN CENTRAL PORT-MAS v3.0
# CONTIENE: LECTURA Y ESCRITURA DEL ARCHIVO config.json (MODO AIS, TARIFAS DnD)
# SIRVE PARA: GESTIONAR EL MODO LIVE/DEMO Y LAS TARIFAS DE DEMURRAGE/DETENTION
# ==============================================================================
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).parent.parent.parent.parent / "config.json"

# Defaults que NUNCA se pierden aunque el archivo falle
_DEFAULTS = {
    "MAP": {"pentagon_radius_deg": 0.6},
    "AIS_MODE": "demo",
    "AIS_API_KEY": "",
    "AUTONOMY_LEVEL": 2,
    "N4_MODE": "demo",
    "DND_RATE": {
        "currency": "USD",
        "trm_cop_per_usd": 4200,
        "demurrage_per_day_usd": 130,
        "detention_per_day_usd": 75,
    },
}


def _load() -> dict:
    try:
        with open(CONFIG_PATH) as f:
            data = json.load(f)
            if data:  # solo retorna si tiene contenido real
                return data
    except Exception:
        pass
    return dict(_DEFAULTS)  # fallback seguro


def _save(config: dict) -> None:
    # Escritura atómica: escribe en .tmp y luego renombra
    tmp = CONFIG_PATH.with_suffix(".tmp")
    try:
        with open(tmp, "w") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        tmp.replace(CONFIG_PATH)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def get_ais_mode() -> str:
    return _load().get("AIS_MODE", "demo")


def set_ais_mode(mode: str) -> None:
    config = _load()
    config["AIS_MODE"] = mode
    _save(config)


def get_dnd_config() -> dict:
    return _load().get("DND_RATE", {})


def get_dnd_daily_usd(risk_score: float) -> float:
    cfg       = get_dnd_config()
    base_rate = cfg.get("demurrage_per_day_usd", 130) + cfg.get("detention_per_day_usd", 75)
    return round(risk_score * base_rate, 2)


# ── AUTONOMY LEVEL ────────────────────────────────────────────────────────────
# 1=MONITOR  2=RECOMMEND  3=DELEGATE  4=AUTONOMOUS

AUTONOMY_LABELS = {
    1: "MONITOR (L1)    — Solo alerta, humano decide todo",
    2: "RECOMMEND (L2)  — Sistema propone, humano aprueba",
    3: "DELEGATE (L3)   — Sistema actúa, humano puede revertir",
    4: "AUTONOMOUS (L4) — Sistema actúa solo si riesgo < 0.3",
}

def get_autonomy_level() -> int:
    return int(_load().get("AUTONOMY_LEVEL", 2))


def set_autonomy_level(level: int) -> None:
    if level not in (1, 2, 3, 4):
        raise ValueError(f"Nivel inválido: {level}. Debe ser 1, 2, 3 o 4.")
    config = _load()
    config["AUTONOMY_LEVEL"] = level
    _save(config)
