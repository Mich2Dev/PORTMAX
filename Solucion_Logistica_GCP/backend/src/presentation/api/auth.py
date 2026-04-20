# ==============================================================================
# ARCHIVO: auth.py — MIDDLEWARE DE AUTENTICACIÓN PORT-MAS v3.0
# CONTIENE: API KEY GUARD PARA ENDPOINTS DE ESCRITURA (POST/PUT/DELETE)
# SIRVE PARA: PROTEGER CAMBIOS DE CONFIGURACIÓN Y AUDITORÍAS SIN AUTENTICACIÓN
# ==============================================================================
import os
import secrets
from fastapi import Header, HTTPException, status
from pathlib import Path
import json

CONFIG_PATH = Path(__file__).parent.parent.parent.parent.parent / "config.json"

def _get_api_key() -> str:
    """Lee la API key del operador desde config.json o variable de entorno."""
    try:
        with open(CONFIG_PATH) as f:
            key = json.load(f).get("OPERATOR_API_KEY", "")
            if key:
                return key
    except Exception:
        pass
    return os.getenv("OPERATOR_API_KEY", "")


def require_operator(x_api_key: str = Header(default=None)):
    """
    Dependency de FastAPI — protege endpoints de escritura.
    El cliente debe enviar el header: X-API-Key: <clave>
    """
    expected = _get_api_key()
    if not expected:
        # Si no hay clave configurada, bloquear todo acceso de escritura
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OPERATOR_API_KEY no configurada en el servidor."
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key inválida o ausente. Header requerido: X-API-Key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
