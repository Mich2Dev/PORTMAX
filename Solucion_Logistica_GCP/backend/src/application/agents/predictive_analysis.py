# ==============================================================================
# ARCHIVO: predictive_analysis.py — ANÁLISIS PREDICTIVO MULTI-AGENTE
# CONTIENE: PIPELINE COMPLETO DE 6 AGENTES PARA ANÁLISIS DE BARCOS EN TRÁNSITO
# SIRVE PARA: EVALUAR RIESGO PREDICTIVO CON TODOS LOS AGENTES COLABORANDO
# ==============================================================================
from typing import Dict
from application.agents.schemas import ContainerState
from application.agents.port_mas_graph import (
    sae_agent_logic, rad_agent_logic
)
from application.agents.hil_agent import hil_agent_logic
from application.agents.ban_agent import ban_agent_logic
from application.agents.cfo_agent import cfo_agent_logic
from application.agents.gov_agent import gov_agent_logic


async def analyze_vessel_predictive(vessel: dict) -> Dict:
    """
    Ejecuta el pipeline completo de 6 agentes para analizar un barco en tránsito.
    
    Flujo:
    1. SAE: Clasifica la carga (HS code)
    2. RAD: Evalúa riesgo predictivo (velocidad objetivo, distancia, jurisdicción)
    3. HIL: Determina nivel de autonomía y si requiere supervisión
    4. BAN: Verifica cumplimiento regulatorio y necesidad de desalojo
    5. CFO: Calcula impacto financiero (DnD potencial)
    6. GOV: Genera veredicto final y firma digital
    
    Returns:
        Dict con risk_score, status, dnd_potential, anomalies, agent_decisions
    """
    
    # Construir estado inicial para el pipeline
    state: ContainerState = {
        "container_id": f"PRED-{vessel['id']}",
        "vessel_name": vessel.get("name", "Unknown"),
        "raw_description": "General containerized cargo",  # TODO: obtener de N4
        "hs_code": None,
        "ciiu_code": None,
        "risk_score": 0.0,
        "anomaly_details": None,
        "current_agent": "START",
        "dnd_daily_potential": 0.0,
        "dnd_monthly_potential": 0.0,
        "financial_savings": 0.0,
        "is_human_verified": False,
        "vessel_speed": vessel.get("target_speed", vessel.get("speed", 0.0)),
        "is_holding": False,
        "audit_trail": [
            f"Análisis predictivo iniciado para {vessel.get('name', 'Unknown')}",
            f"Velocidad objetivo: {vessel.get('target_speed', 0)} kn",
            f"Distancia al puerto: {vessel.get('distance_to_port', 0):.1f} km"
        ],
        "is_complete": False,
        "port_node": vessel.get("port_node", "SPRBAQ"),
        "port_occupancy": 0.65,  # TODO: calcular ocupación real del puerto
        "elapsed_hours": 0,  # Barco en tránsito, aún no ha llegado
        "cargo_type": "general",
        "step_snapshots": [],
        "trace_id": f"PRED-{vessel['id']}-{vessel.get('port_node', 'UNKNOWN')}"
    }
    
    try:
        # Ejecutar pipeline completo
        state = await sae_agent_logic(state)
        state = await rad_agent_logic(state)
        state = await hil_agent_logic(state)
        state = await ban_agent_logic(state)
        state = await cfo_agent_logic(state)
        state = await gov_agent_logic(state)
        
        # Extraer resultados
        return {
            "risk_score": state["risk_score"],
            "status": "RED" if state["risk_score"] > 0.65 else ("YELLOW" if state["risk_score"] > 0.35 else "GREEN"),
            "dnd_daily_potential": state["dnd_daily_potential"],
            "dnd_monthly_potential": state["dnd_monthly_potential"],
            "financial_savings": state["financial_savings"],
            "anomaly_details": state.get("anomaly_details", "Sin anomalías"),
            "active_agent": state["current_agent"],
            "is_human_verified": state["is_human_verified"],
            "audit_trail": state["audit_trail"],
            "agent_decisions": {
                "SAE": next((s for s in state["step_snapshots"] if s["agent"] == "SAE"), {}),
                "RAD": next((s for s in state["step_snapshots"] if s["agent"] == "RAD"), {}),
                "HIL": next((s for s in state["step_snapshots"] if s["agent"] == "HIL"), {}),
                "BAN": next((s for s in state["step_snapshots"] if s["agent"] == "BAN"), {}),
                "CFO": next((s for s in state["step_snapshots"] if s["agent"] == "CFO"), {}),
                "GOV": next((s for s in state["step_snapshots"] if s["agent"] == "GOV"), {}),
            }
        }
        
    except Exception as e:
        print(f"[PREDICTIVE_ANALYSIS] Error analizando {vessel.get('name')}: {e}")
        return {
            "risk_score": 0.5,
            "status": "YELLOW",
            "dnd_daily_potential": 0.0,
            "dnd_monthly_potential": 0.0,
            "financial_savings": 0.0,
            "anomaly_details": f"Error en análisis: {str(e)}",
            "active_agent": "ERROR",
            "is_human_verified": False,
            "audit_trail": [f"Error: {str(e)}"],
            "agent_decisions": {}
        }
