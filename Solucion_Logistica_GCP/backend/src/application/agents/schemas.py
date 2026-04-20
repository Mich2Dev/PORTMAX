# ==============================================================================
# ARCHIVO: schemas.py — ESQUEMAS DE DATOS Y MODELOS PYDANTIC PORT-MAS v3.0
# CONTIENE: DEFINICIÓN DE ContainerState (ESTADO DEL GRAFO) Y RADInput
# SIRVE PARA: TIPADO ESTRICTO DEL ESTADO COMPARTIDO ENTRE TODOS LOS AGENTES ARHIA
# ==============================================================================
from typing import Annotated, List, Optional
from typing_extensions import TypedDict
from pydantic import BaseModel

class ContainerState(TypedDict):
    """Estado persistente de un contenedor en el grafo PORT-MAS."""
    container_id: str
    vessel_name: str
    port_node: Optional[str]          # Código del puerto donde opera el barco
    raw_description: str
    hs_code: Optional[str]
    ciiu_code: Optional[str]
    risk_score: Optional[float]
    anomaly_details: Optional[str]
    current_agent: str
    dnd_daily_potential: float
    dnd_monthly_potential: float
    financial_savings: float      # Proporcionado por Agente CFO
    is_human_verified: bool       # Proporcionado por Agente HIL
    vessel_speed: float           # Telemetría AIS Real
    is_holding: bool              # Detectado por RAD: Patrón de espera
    audit_trail: List[str]        # Rastro de las actuaciones agénticas
    step_snapshots: List[dict]    # Snapshots de I/O por agente
    is_complete: bool
    berth_assignment: Optional[str]   # Muelle asignado por BAN (ej: "MUELLE-7A")
    berth_eta_hours: Optional[float]  # Horas estimadas hasta disponibilidad del muelle


class RADInput(BaseModel):
    """Schema para el Agente RAD (Risk and Anomaly Detection)."""
    container_id: str
    hs_code: str
    eta: str
    port_occupancy: float # 0.0 a 1.0 (Resolución 1059: alerta > 70%)
