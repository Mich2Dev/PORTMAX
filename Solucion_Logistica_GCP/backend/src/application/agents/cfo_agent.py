# ==============================================================================
# ARCHIVO: cfo_agent.py — AGENTE CFO: OPTIMIZACIÓN FINANCIERA PORT-MAS v3.0
# CONTIENE: LÓGICA DE CÁLCULO DE COSTOS DnD (DEMURRAGE & DETENTION) POR CATEGORÍA
# SIRVE PARA: PROYECTAR PÉRDIDAS Y CALCULAR EL AHORRO ESTIMADO POR INTERVENCIÓN ARHIA
# ==============================================================================
# Agente CFO: Cost & Financial Optimization (PORT-MAS v3.0)
import json
from pathlib import Path
from application.agents.schemas import ContainerState

# --- Leer tarifas desde config.json ---
CONFIG_PATH = Path(__file__).parent.parent.parent.parent.parent / "config.json"

def _load_dnd_rate() -> dict:
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f).get("DND_RATE", {})
    except:
        return {}

# Categorías de carga por HS Code con multiplicadores sobre tarifa base
HS_CATEGORY_MULTIPLIERS = {
    "REEFER":  {"hs_prefixes": ["01","02","03","04","05","07","08"], "free_days": 2, "multiplier": 2.5},
    "HAZMAT":  {"hs_prefixes": ["28","29","30"],                     "free_days": 3, "multiplier": 1.8},
    "GENERAL": {"hs_prefixes": [],                                   "free_days": 5, "multiplier": 1.0},
}

def _get_category(hs_code: str) -> dict:
    prefix = hs_code[:2] if hs_code and len(hs_code) >= 2 else "00"
    for name, cat in HS_CATEGORY_MULTIPLIERS.items():
        if prefix in cat["hs_prefixes"]:
            return {"name": name, **cat}
    return {"name": "GENERAL", **HS_CATEGORY_MULTIPLIERS["GENERAL"]}


async def cfo_agent_logic(state: ContainerState) -> ContainerState:
    """
    Nodo CFO: Calcula DnD proyectado usando tarifas del config.json
    Integrado con políticas ARHIA y marcos regulatorios por jurisdicción.
    """
    print(f"--- [EJECUTANDO AGENTE CFO] --- {state['container_id']}")

    # Importar servicios
    from infrastructure.external.arhia_policy_engine import (
        arhia_policy_engine, ARHIAContext, PolicyDecision
    )
    from infrastructure.external.jurisdiction_service import jurisdiction_service
    from datetime import datetime, timezone
    
    port_node = state.get('port_node', 'SPRBAQ')
    framework = jurisdiction_service.get_framework(port_node)
    
    # Crear contexto ARHIA para evaluación de políticas
    arhia_context = ARHIAContext(
        agent_id="CFO",
        jurisdiction=port_node,
        var_exposure=state.get('dnd_monthly_potential', 0.0),
        reliability_score=0.85,
        autonomy_level=2,
        cargo_type=_get_category(state.get("hs_code", "")).get("name", "general").lower(),
        container_id=state['container_id'],
        trace_id=state.get('trace_id', 'unknown'),
        timestamp=datetime.now(timezone.utc)
    )
    
    # Evaluar políticas ARHIA antes del cálculo
    action = {
        "type": "calculate_var",
        "confidence_level": 0.95,
        "required_autonomy_level": 2,
        "jurisdiction": framework.jurisdiction.value
    }
    
    policy_decisions = arhia_policy_engine.evaluate_all_policies(arhia_context, action)
    
    # Verificar si hay denegaciones de política
    denials = [d for d in policy_decisions if d.decision == "deny"]
    if denials:
        state["audit_trail"].append(f"CFO: Bloqueado por política ARHIA - {denials[0].reason}")
        state["current_agent"] = "CFO_BLOCKED"
        return state
    
    # Aplicar modificaciones de política
    modifications = [d for d in policy_decisions if d.decision == "modify"]
    for mod in modifications:
        if mod.policy_id == "POL-4":
            action["confidence_level"] = mod.metadata.get("required", 0.95)
            state["audit_trail"].append(f"CFO: {mod.reason}")

    rate    = _load_dnd_rate()
    demurrage = rate.get("demurrage_per_day_usd", 130)
    detention = rate.get("detention_per_day_usd", 75)
    base_rate = demurrage + detention

    cat = _get_category(state["hs_code"])
    days_in_port = 7
    overdue_days = max(0, days_in_port - cat["free_days"])

    projected_cost = overdue_days * base_rate * cat["multiplier"]

    # Evaluar políticas ARHIA post-cálculo
    post_action = {
        "type": "financial_threshold_check",
        "total_cost": projected_cost,
        "var_exposure": projected_cost,
        "jurisdiction": framework.jurisdiction.value
    }
    
    arhia_context.var_exposure = projected_cost
    post_decisions = arhia_policy_engine.evaluate_all_policies(arhia_context, post_action)
    
    # Verificar escalaciones
    escalations = [d for d in post_decisions if d.decision == "escalate"]
    for esc in escalations:
        state["audit_trail"].append(f"CFO: ESCALACIÓN ARHIA - {esc.reason}")
        if esc.policy_id == "POL-M1":
            state["anomaly_details"] = (state.get("anomaly_details", "") + 
                                       f" {framework.authority}: Excede tiempos máximos permitidos.")
    
    # Generar registro de auditoría ARHIA
    audit_record = arhia_policy_engine.audit_policy_decisions(policy_decisions + post_decisions)
    state["arhia_audit"] = audit_record
    state["regulatory_framework"] = framework.authority

    state["financial_savings"]    = round(projected_cost * 0.25, 2)
    state["dnd_monthly_potential"] = round(projected_cost, 2)
    state["current_agent"]        = "CFO"

    state["audit_trail"].append(
        f"CFO: Cat={cat['name']} | Base=${base_rate}/día | "
        f"Días vencidos={overdue_days} | DnD=${projected_cost:.2f} | "
        f"Ahorro ARHIA=${state['financial_savings']:.2f} USD | "
        f"Marco: {framework.authority} | "
        f"Políticas evaluadas: {len(policy_decisions + post_decisions)}"
    )
    state["step_snapshots"].append({
        "agent": "CFO",
        "input":  {"category": cat["name"], "base_rate_usd": base_rate, "overdue_days": overdue_days, "jurisdiction": framework.jurisdiction.value},
        "output": {"projected_dnd_usd": projected_cost, "savings_usd": state["financial_savings"], "mitigation": "25%", "framework": framework.authority}
    })

    return state
