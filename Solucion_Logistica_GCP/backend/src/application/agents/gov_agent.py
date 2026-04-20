# ==============================================================================
# ARCHIVO: gov_agent.py — AGENTE GOV: GOBERNANZA Y AUDITORÍA PORT-MAS v3.0
# CONTIENE: FIRMA ECDSA REAL (secp256r1) + PERSISTENCIA EN LEDGER VIGÍA
# ==============================================================================
import hashlib
import json
from application.agents.schemas import ContainerState
from infrastructure.external.vigia_exporter import VigiaExporter

# Firma ECDSA con cryptography (ya en requirements.txt)
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
from pathlib import Path
import base64

# Clave privada ARHIA — se genera una vez y se reutiliza en memoria
# En producción: cargar desde Secret Manager / archivo .pem protegido
_ARHIA_KEY_PATH = Path(__file__).parent.parent.parent.parent.parent / ".arhia_key.pem"

def _get_or_create_key() -> ec.EllipticCurvePrivateKey:
    """Carga o genera la clave privada ECDSA ARHIA (secp256r1 / P-256)."""
    if _ARHIA_KEY_PATH.exists():
        try:
            with open(_ARHIA_KEY_PATH, "rb") as f:
                return serialization.load_pem_private_key(f.read(), password=None)
        except Exception:
            pass
    # Generar nueva clave
    key = ec.generate_private_key(ec.SECP256R1(), default_backend())
    with open(_ARHIA_KEY_PATH, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ))
    return key

_ARHIA_PRIVATE_KEY = _get_or_create_key()
_ARHIA_PUBLIC_KEY  = _ARHIA_PRIVATE_KEY.public_key()


def _sign_ecdsa(payload: str) -> str:
    """Firma el payload con ECDSA P-256 y devuelve la firma en base64."""
    signature = _ARHIA_PRIVATE_KEY.sign(
        payload.encode(),
        ec.ECDSA(hashes.SHA256())
    )
    return base64.b64encode(signature).decode()


def _get_pubkey_hex() -> str:
    """Devuelve la clave pública en formato hex comprimido para el audit trail."""
    pub_bytes = _ARHIA_PUBLIC_KEY.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.CompressedPoint
    )
    return pub_bytes.hex()


async def gov_agent_logic(state: ContainerState) -> ContainerState:
    """
    Nodo GOV: Auditoría final con firma ECDSA real (secp256r1 / P-256).
    Sella el pipeline ARHIA con criptografía real y persiste en el Ledger VIGÍA.
    """
    print(f"--- [EJECUTANDO AGENTE GOV] --- Auditoría final: {state['container_id']}")

    # Payload a firmar — todos los campos críticos del pipeline
    data_to_seal = {
        "id":               state["container_id"],
        "vessel":           state["vessel_name"],
        "hs_code":          state["hs_code"],
        "risk_score":       state["risk_score"],
        "financial_savings":state["financial_savings"],
        "is_human_verified":state["is_human_verified"],
        "audit_trail":      state["audit_trail"],
    }
    seal_payload   = json.dumps(data_to_seal, sort_keys=True)

    # Hash SHA-256 del payload (integridad)
    integrity_hash = hashlib.sha256(seal_payload.encode()).hexdigest()

    # Firma ECDSA real
    try:
        ecdsa_signature = _sign_ecdsa(seal_payload)
        pubkey_hex      = _get_pubkey_hex()
        sig_short       = ecdsa_signature[:24] + "..."
        state["audit_trail"].append(
            f"GOV: Firma ECDSA P-256 generada. Hash={integrity_hash[:12]}... "
            f"Sig={sig_short} PubKey={pubkey_hex[:16]}..."
        )
        # Guardar firma completa en snapshots
        if "step_snapshots" not in state:
            state["step_snapshots"] = []
        state["step_snapshots"].append({
            "agent":  "GOV",
            "input":  {"savings": state["financial_savings"], "risk": state["risk_score"]},
            "output": {
                "hash":      integrity_hash[:16],
                "signature": ecdsa_signature,
                "pubkey":    pubkey_hex,
                "algorithm": "ECDSA-P256-SHA256",
                "vigia":     "Emitido"
            }
        })
    except Exception as e:
        # Fallback a SHA-256 si falla la firma
        state["audit_trail"].append(
            f"GOV: Sello SHA-256 (fallback ECDSA): {integrity_hash[:16]}... Error: {e}"
        )

    # Persistencia en Ledger VIGÍA
    try:
        VigiaExporter.save_to_ledger(state)
        state["audit_trail"].append("GOV: Reporte VIGÍA (Res. 1059) emitido exitosamente.")
    except Exception as e:
        state["audit_trail"].append(f"GOV ALERT: Error de persistencia: {str(e)}")

    state["current_agent"] = "GOV"
    state["is_complete"]   = True
    return state
