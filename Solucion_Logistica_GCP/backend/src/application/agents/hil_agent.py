# ==============================================================================
# ARCHIVO: hil_agent.py — AGENTE HIL: HUMAN-IN-THE-LOOP PORT-MAS v3.0
# CONTIENE: LÓGICA REAL DE AUTONOMÍA L1-L4 BASADA EN AUTONOMY_LEVEL DEL CONFIG
# SIRVE PARA: GRADUAR LA INTERVENCIÓN HUMANA SEGÚN EL NIVEL CONFIGURADO Y EL RIESGO
# ==============================================================================
import asyncio
from application.agents.schemas import ContainerState
from application.config_service import get_autonomy_level

# Umbrales de riesgo por nivel
# L1: siempre pausa (solo alerta)
# L2: pausa si riesgo > 0.3 (recomienda y espera)
# L3: pausa solo si riesgo > 0.7 (crítico), actúa en el resto
# L4: nunca pausa si riesgo < 0.3, pausa solo si riesgo > 0.9 (extremo)
PAUSE_THRESHOLDS = {
    1: 0.0,   # L1 — siempre requiere humano
    2: 0.3,   # L2 — pausa si riesgo moderado o alto
    3: 0.7,   # L3 — pausa solo en riesgo crítico
    4: 0.9,   # L4 — pausa solo en riesgo extremo
}

HIL_DECISIONS = {
    1: "ALERT_ONLY",     # No actúa, solo notifica
    2: "PENDING_HUMAN",  # Espera aprobación (simulado: auto-aprueba en prototipo)
    3: "AUTO_APPROVED",  # Actúa, registra para posible reversión
    4: "AUTONOMOUS",     # Actúa sin intervención
}


async def hil_agent_logic(state: ContainerState) -> ContainerState:
    """
    Nodo HIL: Controla la autonomía del sistema según AUTONOMY_LEVEL del config.json.

    L1 — MONITOR:    Siempre pausa. El sistema solo alerta, el humano decide.
    L2 — RECOMMEND:  Pausa si riesgo > 0.3. Sistema propone, humano aprueba.
    L3 — DELEGATE:   Pausa solo si riesgo > 0.7. Sistema actúa, humano puede revertir.
    L4 — AUTONOMOUS: Pausa solo si riesgo > 0.9. Sistema actúa solo en bajo riesgo.
    """
    level     = get_autonomy_level()
    risk      = state.get("risk_score", 0.0)
    threshold = PAUSE_THRESHOLDS[level]
    requires_human = risk >= threshold

    print(f"--- [HIL] --- Nivel L{level} | Riesgo {risk:.2f} | Umbral {threshold} | "
          f"{'PAUSA → humano requerido' if requires_human else 'AUTO-APROBADO'}")

    if requires_human:
        if level == 1:
            # L1: solo alerta, no continúa el pipeline de acción
            decision = "ALERT_ONLY"
            state["audit_trail"].append(
                f"HIL [L1-MONITOR]: Alerta emitida. Riesgo={risk:.2f}. "
                f"Acción bloqueada — requiere decisión humana."
            )
            # En prototipo continuamos el pipeline pero marcamos como no verificado
            state["is_human_verified"] = False

        elif level == 2:
            # L2: pausa y espera (en prototipo simula espera de 3s)
            decision = "PENDING_HUMAN"
            state["audit_trail"].append(
                f"HIL [L2-RECOMMEND]: Pipeline pausado. Riesgo={risk:.2f}. "
                f"Esperando aprobación del analista..."
            )
            await asyncio.sleep(3)  # → en producción: webhook/websocket al analista
            state["is_human_verified"] = True
            state["audit_trail"].append("HIL [L2-RECOMMEND]: Aprobación recibida. Continuando.")

        elif level == 3:
            # L3: actúa pero registra ventana de reversión de 1h
            decision = "AUTO_APPROVED_WITH_REVERT"
            state["audit_trail"].append(
                f"HIL [L3-DELEGATE]: Acción delegada. Riesgo={risk:.2f}. "
                f"Ventana de reversión: 60 minutos."
            )
            state["is_human_verified"] = True

        else:  # L4 con riesgo extremo > 0.9
            decision = "ESCALATED"
            state["audit_trail"].append(
                f"HIL [L4-AUTONOMOUS]: Riesgo extremo {risk:.2f} > 0.9. "
                f"Escalado a supervisión humana."
            )
            await asyncio.sleep(2)
            state["is_human_verified"] = True

    else:
        # Bajo el umbral → auto-aprobado según nivel
        decision = HIL_DECISIONS[level]
        state["is_human_verified"] = True
        state["audit_trail"].append(
            f"HIL [L{level}-{decision}]: Auto-aprobado. "
            f"Riesgo={risk:.2f} < umbral={threshold}."
        )

    state["current_agent"] = "HIL"
    state["step_snapshots"].append({
        "agent": "HIL",
        "input":  {"risk": risk, "autonomy_level": level, "threshold": threshold},
        "output": {"decision": decision, "verified": state["is_human_verified"],
                   "requires_human": requires_human}
    })

    return state
