# ==============================================================================
# ARCHIVO: ban_agent.py — AGENTE BAN: NEGOCIADOR DE ATRAQUE PORT-MAS v4.0
# CONTIENE: ASIGNACIÓN DE MUELLE, GESTIÓN DE DESALOJO Y CUMPLIMIENTO REGULATORIO
# ==============================================================================
from application.agents.schemas import ContainerState
import random

# ── Muelles por puerto ─────────────────────────────────────────────────────────
_BERTHS = {
    # Barranquilla — SPRBAQ / BAQ
    'SPRBAQ': ['MUELLE-1', 'MUELLE-2', 'MUELLE-3', 'MUELLE-4', 'MUELLE-5'],
    'BAQ':    ['MUELLE-1', 'MUELLE-2', 'MUELLE-3', 'MUELLE-4', 'MUELLE-5'],
    # Cartagena — SPRC / CTG
    'SPRC':   ['MUELLE-A', 'MUELLE-B', 'MUELLE-C', 'MUELLE-D', 'MUELLE-E', 'MUELLE-F'],
    'CTG':    ['MUELLE-A', 'MUELLE-B', 'MUELLE-C', 'MUELLE-D', 'MUELLE-E', 'MUELLE-F'],
    # Buenaventura — SPRBUN / TCBUEN / BUN
    'SPRBUN': ['MUELLE-101', 'MUELLE-102', 'MUELLE-103', 'MUELLE-104'],
    'TCBUEN': ['MUELLE-T1',  'MUELLE-T2',  'MUELLE-T3',  'MUELLE-T4'],
    'BUN':    ['MUELLE-101', 'MUELLE-102', 'MUELLE-103', 'MUELLE-104'],
    # Santa Marta — SPSM / SMR
    'SPSM':   ['MUELLE-SM1', 'MUELLE-SM2', 'MUELLE-SM3'],
    'SMR':    ['MUELLE-SM1', 'MUELLE-SM2', 'MUELLE-SM3'],
    # Puertos internacionales
    'MIA':    ['BERTH-1', 'BERTH-2', 'BERTH-3', 'BERTH-4'],
    'RTM':    ['BERTH-A', 'BERTH-B', 'BERTH-C', 'BERTH-D', 'BERTH-E'],
    'SHA':    ['BERTH-W1', 'BERTH-W2', 'BERTH-W3', 'BERTH-E1', 'BERTH-E2'],
    'SIN':    ['BERTH-N1', 'BERTH-N2', 'BERTH-S1', 'BERTH-S2'],
}

# Muelles especializados por tipo de carga (HS code prefix)
_SPECIALIZED_BERTHS = {
    '27': 'MUELLE-COMBUSTIBLES',   # Combustibles minerales
    '28': 'MUELLE-QUIMICOS',       # Productos químicos inorgánicos
    '29': 'MUELLE-QUIMICOS',       # Productos químicos orgánicos
    '01': 'MUELLE-PERECEDEROS',    # Animales vivos
    '03': 'MUELLE-PERECEDEROS',    # Pescados
    '04': 'MUELLE-PERECEDEROS',    # Lácteos
    '08': 'MUELLE-PERECEDEROS',    # Frutas
    '89': 'MUELLE-NAVAL',          # Barcos y embarcaciones
}


def _assign_berth(port_node: str, hs_code: str, risk_score: float) -> tuple[str, float]:
    """
    Asigna un muelle según puerto, tipo de carga y riesgo.
    Retorna (muelle_asignado, horas_hasta_disponibilidad).
    """
    hs_prefix = str(hs_code or '00')[:2]

    # Carga especializada → muelle dedicado
    if hs_prefix in _SPECIALIZED_BERTHS:
        berth = _SPECIALIZED_BERTHS[hs_prefix]
        eta_h = round(random.uniform(1.0, 4.0), 1)
        return berth, eta_h

    # Muelle estándar del puerto
    berths = _BERTHS.get(port_node, ['MUELLE-GENERAL'])
    # Riesgo alto → muelle prioritario (primero de la lista)
    if risk_score > 0.65:
        berth = berths[0]
        eta_h = round(random.uniform(0.5, 2.0), 1)
    elif risk_score > 0.35:
        berth = berths[min(1, len(berths) - 1)]
        eta_h = round(random.uniform(2.0, 6.0), 1)
    else:
        berth = random.choice(berths)
        eta_h = round(random.uniform(4.0, 12.0), 1)

    return berth, eta_h


async def ban_agent_logic(state: ContainerState) -> ContainerState:
    """
    Nodo BAN: Asigna muelle, gestiona desalojo y verifica cumplimiento regulatorio.
    """
    print(f"--- [EJECUTANDO AGENTE BAN] --- Contenedor: {state['container_id']}")

    from infrastructure.external.arhia_policy_engine import (
        arhia_policy_engine, ARHIAContext
    )
    from infrastructure.external.jurisdiction_service import jurisdiction_service
    from datetime import datetime, timezone

    port_node          = state.get('port_node', 'SPRBAQ')
    framework          = jurisdiction_service.get_framework(port_node)
    cargo_type         = state.get('cargo_type', 'general')
    max_dwell_hours    = jurisdiction_service.get_max_dwell_hours(port_node, cargo_type)
    current_dwell_hours= state.get('elapsed_hours', 0)
    hs_code            = state.get('hs_code', '000000')
    risk_score         = state.get('risk_score', 0.0)

    # ── Asignación de muelle ──────────────────────────────────────────────────
    berth, berth_eta = _assign_berth(port_node, hs_code, risk_score)
    state['berth_assignment'] = berth
    state['berth_eta_hours']  = berth_eta

    # ── Contexto ARHIA ────────────────────────────────────────────────────────
    arhia_context = ARHIAContext(
        agent_id="BAN",
        jurisdiction=port_node,
        var_exposure=state.get('dnd_monthly_potential', 0.0),
        reliability_score=0.88,
        autonomy_level=2,
        cargo_type=cargo_type,
        container_id=state['container_id'],
        trace_id=state.get('trace_id', 'unknown'),
        timestamp=datetime.now(timezone.utc)
    )

    action = {
        "type": "schedule_eviction",
        "predicted_dwell_hours": current_dwell_hours,
        "required_autonomy_level": 2,
        "jurisdiction": framework.jurisdiction.value
    }

    policy_decisions = arhia_policy_engine.evaluate_all_policies(arhia_context, action)

    # Verificar denegaciones
    denials = [d for d in policy_decisions if d.decision == "deny"]
    if denials:
        state["audit_trail"].append(
            f"BAN: Bloqueado por política ARHIA — {denials[0].reason} | "
            f"Muelle asignado: {berth} (en espera)"
        )
        state["current_agent"] = "BAN_BLOCKED"
        return state

    # Verificar escalaciones
    for esc in [d for d in policy_decisions if d.decision == "escalate"]:
        state["audit_trail"].append(f"BAN: ESCALACIÓN ARHIA — {esc.reason}")
        if esc.policy_id == "POL-M1":
            state["anomaly_details"] = (state.get("anomaly_details", "") +
                f" {framework.authority}: Excede {max_dwell_hours}h permitidas.")

    # ── Lógica de desalojo ────────────────────────────────────────────────────
    if risk_score > 0.7 or current_dwell_hours > max_dwell_hours:
        departure_window = datetime.now() + __import__('datetime').timedelta(hours=24)
        state['anomaly_details'] = (state['anomaly_details'] or "") + \
            f" => BAN: Desalojo mandatario programado para {departure_window.strftime('%Y-%m-%d %H:%M')}."
        state['dnd_monthly_potential'] *= 0.85

        state["audit_trail"].append(
            f"BAN: Desalojo programado. Dwell={current_dwell_hours}h > límite={max_dwell_hours}h. "
            f"Marco: {framework.authority}. Muelle asignado: {berth} | "
            f"Disponible en: {berth_eta}h. Ahorro proyectado: 15%."
        )
    else:
        state["audit_trail"].append(
            f"BAN: Sin desalojo requerido. Dwell={current_dwell_hours}h < límite={max_dwell_hours}h. "
            f"Riesgo={risk_score:.2f}. Marco: {framework.authority}. "
            f"Muelle asignado: {berth} | Disponible en: {berth_eta}h."
        )

    # ── Audit ARHIA ───────────────────────────────────────────────────────────
    audit_record = arhia_policy_engine.audit_policy_decisions(policy_decisions)
    state["arhia_audit"] = {**state.get("arhia_audit", {}), "BAN": audit_record}
    state["regulatory_framework"] = framework.authority

    state['current_agent'] = "BAN"
    state['step_snapshots'].append({
        "agent": "BAN",
        "input": {
            "risk": risk_score,
            "hs": hs_code,
            "dwell_hours": current_dwell_hours,
            "jurisdiction": framework.jurisdiction.value
        },
        "output": {
            "reduction": "15%" if risk_score > 0.7 else "No aplica",
            "new_monthly": state['dnd_monthly_potential'],
            "decreto_compliant": current_dwell_hours <= max_dwell_hours,
            "berth": berth,
            "berth_eta_hours": berth_eta,
            "compliance": f"Verificado — {framework.authority}",
        }
    })

    return state
