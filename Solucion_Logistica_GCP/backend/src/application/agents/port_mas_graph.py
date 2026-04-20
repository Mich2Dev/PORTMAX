# ==============================================================================
# ARCHIVO: port_mas_graph.py — GRAFO LANGGRAPH COMPLETO PORT-MAS v3.0
# CONTIENE: DEFINICIÓN Y COMPILACIÓN DEL PIPELINE DE 6 AGENTES ARHIA (SAE→RAD→HIL→BAN→CFO→GOV)
# SIRVE PARA: ORQUESTAR LA EJECUCIÓN SECUENCIAL DE TODOS LOS AGENTES DE AUDITORÍA
# ==============================================================================
# LangGraph Implementation: PORT-MAS v3.0 - FULL AGENTIC SUITE (6 AGENTS)
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from application.agents.schemas import ContainerState
from infrastructure.external.standardization import StandardizationService
from application.agents.hil_agent import hil_agent_logic
from application.agents.ban_agent import ban_agent_logic
from application.agents.cfo_agent import cfo_agent_logic
from application.agents.gov_agent import gov_agent_logic
import random

# Iniciar servicios
std_service = StandardizationService()

# --- NODOS DEL GRAFO (SAE Y RAD) ---

async def sae_agent_logic(state: ContainerState) -> ContainerState:
    """Nodo SAE: Scanning and Cargo Standardization."""
    # Snapshot I/O (v25.0)
    input_val = state['raw_description']
    result = await std_service.standardize(input_val)
    
    state['hs_code'] = result.hs_code
    state['ciiu_code'] = result.ciiu_code
    state['current_agent'] = "SAE"
    state['audit_trail'] = [f"SAE: Estandarización HS {result.hs_code}."]
    
    if 'step_snapshots' not in state: state['step_snapshots'] = []
    state['step_snapshots'].append({
        "agent": "SAE",
        "input": {"raw": input_val},
        "output": {"hs_code": result.hs_code, "ciiu": result.ciiu_code}
    })
    return state

async def rad_agent_logic(state: ContainerState) -> ContainerState:
    """Nodo RAD: Risk and Anomaly Detection con IA Marítima."""
    print(f"--- [EJECUTANDO AGENTE RAD] --- HS Code: {state['hs_code']}")
    
    # Importar servicio de jurisdicción
    from infrastructure.external.jurisdiction_service import jurisdiction_service
    
    port_node = state.get('port_node', 'SPRBAQ')
    framework = jurisdiction_service.get_framework(port_node)
    max_occupancy_threshold = jurisdiction_service.get_max_occupancy_threshold(port_node)
    
    port_occupancy = state.get('port_occupancy', 0.5)
    risk_score = 0.2
    
    # Detección de Patrón de Espera (Holding Pattern)
    state['is_holding'] = state.get('vessel_speed', 0) < 0.5
    if state['is_holding']:
        risk_score += 0.4
        state['anomaly_details'] = "HOLDING_PATTERN: Nave estática en zona de fondeo (Riesgo DnD ALTO)."
    
    # Regla de Ocupación - usar umbral correcto según jurisdicción
    if port_occupancy > max_occupancy_threshold:
        risk_score += 0.3
        state['anomaly_details'] = state.get('anomaly_details', '') + f" Alerta Ocupación {port_occupancy*100:.1f}% (umbral: {max_occupancy_threshold*100:.0f}%)."
    
    # Regla por Mercancía Crítica
    if state['hs_code'] and state['hs_code'].startswith("84"): 
        risk_score += 0.1
    
    state['risk_score'] = min(risk_score, 1.0)
    state['dnd_daily_potential'] = state['risk_score'] * 1200
    state['dnd_monthly_potential'] = state['dnd_daily_potential'] * 30
    state['current_agent'] = "RAD"
    state['port_jurisdiction'] = framework.jurisdiction.value
    state['regulatory_framework'] = framework.authority
    
    msg = f"RAD: Riesgo {state['risk_score']:.2f}. Jurisdicción: {framework.jurisdiction.value}. "
    if state['is_holding']: msg += "PATRÓN DE ESPERA DETECTADO. "
    state['audit_trail'].append(msg)
    
    state['step_snapshots'].append({
        "agent": "RAD",
        "input": {"hs_code": state['hs_code'], "speed": state.get('vessel_speed', 0), "port": port_node},
        "output": {"risk": state['risk_score'], "is_holding": state['is_holding'], "jurisdiction": framework.jurisdiction.value}
    })
    
    return state


# --- CONSTRUCCIÓN DEL GRAFO FULL ---

def create_port_mas_graph():
    workflow = StateGraph(ContainerState)
    
    # Definir 6 Nodos
    workflow.add_node("sae", sae_agent_logic)
    workflow.add_node("rad", rad_agent_logic)
    workflow.add_node("hil", hil_agent_logic)
    workflow.add_node("ban", ban_agent_logic)
    workflow.add_node("cfo", cfo_agent_logic)
    workflow.add_node("gov", gov_agent_logic)
    
    # Orquestación Lineal (Full Pipeline)
    workflow.set_entry_point("sae")
    workflow.add_edge("sae", "rad")
    workflow.add_edge("rad", "hil")
    workflow.add_edge("hil", "ban")
    workflow.add_edge("ban", "cfo")
    workflow.add_edge("cfo", "gov")
    workflow.add_edge("gov", END)
    
    return workflow.compile()

# Instancia del cerebro full
port_mas_ai_brain = create_port_mas_graph()
