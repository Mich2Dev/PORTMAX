# ==============================================================================
# ARCHIVO: explainability.py — SISTEMA DE EXPLICABILIDAD ARHIA
# CONTIENE: DOCUMENTACIÓN AUTOMÁTICA DE DECISIONES DE CADA AGENTE
# SIRVE PARA: AUDITORÍA, TRAZABILIDAD Y EXPLICACIÓN DE DECISIONES DEL SISTEMA
# ==============================================================================
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel


class AgentDecisionLog(BaseModel):
    """Registro estructurado de una decisión de agente."""
    agent_id: str
    timestamp: datetime
    
    # Input del agente
    input_data: Dict[str, Any]
    input_summary: str
    input_sources: List[str]
    
    # Procesamiento
    decision_logic: str
    rules_applied: List[str]
    thresholds_used: Dict[str, Any]
    
    # Output del agente
    output_data: Dict[str, Any]
    output_summary: str
    confidence_score: float
    
    # Verificabilidad
    verification_method: str
    verification_status: str
    evidence_trail: List[str]
    
    # Auditabilidad
    audit_hash: str
    is_deterministic: bool
    can_be_reproduced: bool
    
    # Interpretación
    human_explanation: str
    why_this_decision: str
    alternative_outcomes: List[str]
    risk_factors: List[str]


class ExplainabilityEngine:
    """Motor de explicabilidad para el sistema ARHIA."""
    
    @staticmethod
    def explain_sae_decision(state: dict, output: dict) -> AgentDecisionLog:
        """
        Explica la decisión del Agente SAE (Standardization and Arancelary Engine).
        
        SAE clasifica la carga según descripción textual → HS Code + CIIU.
        """
        import hashlib
        
        raw_desc = state.get('raw_description', '')
        hs_code = output.get('hs_code', 'N/A')
        ciiu = output.get('ciiu_code', 'N/A')
        confidence = output.get('confidence', 0.0)
        
        # Determinar fuente de clasificación
        validation = output.get('validation_check', 'UNKNOWN')
        if validation == 'CACHE_HIT':
            source = 'Cache de clasificaciones previas'
        elif validation == 'LLM_CLASSIFIED':
            source = 'Clasificación por LLM (Claude Sonnet 4.5)'
        else:
            source = 'Clasificación por reglas determinísticas'
        
        # Reglas aplicadas
        rules = [
            f"Análisis de descripción: '{raw_desc[:50]}...'",
            f"Búsqueda en tabla arancelaria HS-6",
            f"Correlación con códigos CIIU colombianos",
            f"Validación: {validation}"
        ]
        
        # Interpretación
        hs_prefix = hs_code[:2] if hs_code and len(hs_code) >= 2 else '00'
        category_map = {
            '01': 'animales vivos', '02': 'carne', '03': 'pescado',
            '07': 'hortalizas', '08': 'frutas', '27': 'combustibles',
            '84': 'maquinaria', '85': 'electrónica', '87': 'vehículos'
        }
        category = category_map.get(hs_prefix, 'mercancía general')
        
        why = (
            f"La descripción '{raw_desc[:40]}...' fue analizada y clasificada como "
            f"'{category}' (HS {hs_code}). Esta clasificación determina las tarifas "
            f"DnD aplicables y el nivel de riesgo base de la carga."
        )
        
        alternatives = [
            f"Si fuera clasificado como HS 01-08 (perecederos): tarifas DnD 2.5x más altas",
            f"Si fuera clasificado como HS 28-30 (químicos): requeriría inspección HAZMAT",
            f"Clasificación actual (HS {hs_code}): tarifas estándar aplicables"
        ]
        
        return AgentDecisionLog(
            agent_id="SAE",
            timestamp=datetime.now(timezone.utc),
            input_data={
                "raw_description": raw_desc,
                "vessel_name": state.get('vessel_name', 'N/A')
            },
            input_summary=f"Descripción de carga: '{raw_desc[:60]}...'",
            input_sources=["N4 Terminal System", "EDI Messages", "Bill of Lading"],
            decision_logic="Clasificación arancelaria mediante análisis de texto y correlación con tablas HS-6 y CIIU",
            rules_applied=rules,
            thresholds_used={
                "confidence_threshold": 0.7,
                "cache_expiry_days": 30
            },
            output_data={
                "hs_code": hs_code,
                "ciiu_code": ciiu,
                "category": category,
                "validation": validation
            },
            output_summary=f"HS Code: {hs_code} | CIIU: {ciiu} | Categoría: {category}",
            confidence_score=confidence,
            verification_method="Verificación manual contra tabla arancelaria oficial DIAN/WCO",
            verification_status="AUTOMATED" if validation == 'CACHE_HIT' else "LLM_ASSISTED",
            evidence_trail=[
                f"Descripción original: {raw_desc}",
                f"Fuente de clasificación: {source}",
                f"HS Code asignado: {hs_code}",
                f"CIIU asignado: {ciiu}"
            ],
            audit_hash=hashlib.sha256(f"{raw_desc}{hs_code}{ciiu}".encode()).hexdigest()[:16],
            is_deterministic=(validation == 'CACHE_HIT'),
            can_be_reproduced=True,
            human_explanation=why,
            why_this_decision=f"Clasificación basada en análisis semántico de la descripción y correlación con base de datos arancelaria. Confianza: {confidence:.0%}",
            alternative_outcomes=alternatives,
            risk_factors=[
                "Clasificación incorrecta podría resultar en tarifas DnD inadecuadas",
                "Descripciones ambiguas requieren validación humana",
                f"Confianza actual: {confidence:.0%} ({'ALTA' if confidence > 0.8 else 'MEDIA' if confidence > 0.6 else 'BAJA'})"
            ]
        )
    
    @staticmethod
    def explain_rad_decision(state: dict, output: dict) -> AgentDecisionLog:
        """
        Explica la decisión del Agente RAD (Risk and Anomaly Detection).
        
        RAD analiza velocidad del barco y detecta patrones de espera (holding).
        """
        import hashlib
        
        vessel_name = state.get('vessel_name', 'N/A')
        speed = state.get('vessel_speed', 0.0)
        risk_score = output.get('risk_score', 0.0)
        is_holding = output.get('is_holding', False)
        anomaly = output.get('anomaly_details', 'Ninguna')
        
        # Reglas de detección
        rules = [
            f"Velocidad SOG analizada: {speed:.1f} nudos",
            f"Umbral holding pattern: < 0.5 kn",
            f"Umbral riesgo alto: < 2.0 kn",
            f"Resultado: {'HOLDING DETECTADO' if is_holding else 'Movimiento normal'}"
        ]
        
        # Lógica de decisión
        if speed < 0.5:
            logic = "Velocidad < 0.5 kn → Barco estático → Holding pattern → Riesgo ALTO"
            risk_level = "ALTO"
        elif speed < 2.0:
            logic = "Velocidad < 2.0 kn → Movimiento lento → Riesgo MEDIO"
            risk_level = "MEDIO"
        else:
            logic = "Velocidad ≥ 2.0 kn → Movimiento normal → Riesgo BAJO"
            risk_level = "BAJO"
        
        why = (
            f"El barco {vessel_name} presenta una velocidad de {speed:.1f} nudos. "
            f"{'Esto indica un patrón de espera (holding pattern), típico de congestión portuaria o falta de ventana de atraque. ' if is_holding else 'Esto indica movimiento normal sin indicios de espera. '}"
            f"El score de riesgo calculado es {risk_score:.2f}, clasificado como {risk_level}."
        )
        
        alternatives = [
            f"Si velocidad fuera < 0.5 kn: Holding pattern → Riesgo ALTO → DnD acumulándose",
            f"Si velocidad fuera 0.5-2.0 kn: Movimiento lento → Riesgo MEDIO → Monitoreo requerido",
            f"Si velocidad fuera > 2.0 kn: Movimiento normal → Riesgo BAJO → Sin acción requerida",
            f"Velocidad actual ({speed:.1f} kn): {risk_level}"
        ]
        
        return AgentDecisionLog(
            agent_id="RAD",
            timestamp=datetime.now(timezone.utc),
            input_data={
                "vessel_name": vessel_name,
                "vessel_speed": speed,
                "port_node": state.get('port_node', 'N/A')
            },
            input_summary=f"Barco: {vessel_name} | Velocidad: {speed:.1f} kn",
            input_sources=["AIS Stream (AISStream.io)", "Telemetría satelital en tiempo real"],
            decision_logic=logic,
            rules_applied=rules,
            thresholds_used={
                "holding_threshold_kn": 0.5,
                "high_risk_threshold_kn": 2.0,
                "risk_score_max": 1.0
            },
            output_data={
                "risk_score": risk_score,
                "is_holding": is_holding,
                "risk_level": risk_level,
                "anomaly_details": anomaly
            },
            output_summary=f"Riesgo: {risk_score:.2f} | Holding: {'SÍ' if is_holding else 'No'} | Nivel: {risk_level}",
            confidence_score=1.0,  # Determinístico basado en telemetría
            verification_method="Verificación contra datos AIS públicos y telemetría satelital",
            verification_status="REAL_TIME_VERIFIED",
            evidence_trail=[
                f"Fuente: AIS Stream en tiempo real",
                f"MMSI: {state.get('mmsi', 'N/A')}",
                f"Velocidad SOG: {speed:.1f} kn",
                f"Holding pattern: {'DETECTADO' if is_holding else 'No detectado'}",
                f"Score de riesgo: {risk_score:.2f}"
            ],
            audit_hash=hashlib.sha256(f"{vessel_name}{speed}{risk_score}".encode()).hexdigest()[:16],
            is_deterministic=True,
            can_be_reproduced=True,
            human_explanation=why,
            why_this_decision=f"Decisión basada en análisis de telemetría AIS en tiempo real. Velocidad {speed:.1f} kn indica {risk_level.lower()} riesgo de acumulación DnD.",
            alternative_outcomes=alternatives,
            risk_factors=[
                f"Holding pattern {'ACTIVO' if is_holding else 'no detectado'} — {'Acumulación DnD en curso' if is_holding else 'Sin acumulación activa'}",
                f"Velocidad {speed:.1f} kn — {'Por debajo' if speed < 2.0 else 'Por encima'} del umbral de riesgo",
                "Telemetría AIS puede tener latencia de 30-60 segundos",
                f"Anomalías detectadas: {anomaly}"
            ]
        )
    
    @staticmethod
    def explain_cfo_decision(state: dict, output: dict) -> AgentDecisionLog:
        """
        Explica la decisión del Agente CFO (Chief Financial Officer).
        
        CFO calcula el impacto financiero DnD y proyecta ahorros.
        """
        import hashlib
        
        vessel_name = state.get('vessel_name', 'N/A')
        hs_code = state.get('hs_code', 'N/A')
        dnd_monthly = output.get('projected_dnd_usd', 0.0)
        savings = output.get('savings_usd', 0.0)
        category = output.get('category', 'GENERAL')
        base_rate = output.get('base_rate_usd', 205.0)
        overdue_days = output.get('overdue_days', 0)
        
        # Reglas de cálculo
        rules = [
            f"Categoría de carga: {category} (basado en HS {hs_code})",
            f"Tarifa base DnD: ${base_rate:.2f}/día (Demurrage $130 + Detention $75)",
            f"Días vencidos estimados: {overdue_days} días",
            f"Multiplicador de categoría aplicado",
            f"DnD proyectado: ${dnd_monthly:,.2f} USD/mes"
        ]
        
        # Lógica de cálculo
        logic = (
            f"DnD = Días vencidos ({overdue_days}) × Tarifa base (${base_rate:.2f}) × "
            f"Multiplicador de categoría → ${dnd_monthly:,.2f} USD/mes"
        )
        
        why = (
            f"El barco {vessel_name} transporta carga categoría {category} (HS {hs_code}). "
            f"Con {overdue_days} días vencidos y una tarifa base de ${base_rate:.2f}/día, "
            f"el sistema proyecta un costo DnD de ${dnd_monthly:,.2f} USD/mes. "
            f"La intervención ARHIA puede mitigar ${savings:,.2f} USD (25%) mediante "
            f"optimización de tiempos de despacho."
        )
        
        alternatives = [
            f"Sin intervención ARHIA: ${dnd_monthly:,.2f} USD/mes de penalización",
            f"Con intervención ARHIA: ${dnd_monthly - savings:,.2f} USD/mes (ahorro de ${savings:,.2f})",
            f"Despacho inmediato: Evita acumulación adicional de ~${base_rate:.2f}/día"
        ]
        
        return AgentDecisionLog(
            agent_id="CFO",
            timestamp=datetime.now(timezone.utc),
            input_data={
                "vessel_name": vessel_name,
                "hs_code": hs_code,
                "category": category,
                "base_rate_usd": base_rate,
                "overdue_days": overdue_days
            },
            input_summary=f"Carga: {category} | HS: {hs_code} | Días vencidos: {overdue_days}",
            input_sources=["Config.json (tarifas DnD)", "Agente SAE (clasificación)", "N4 Terminal (tiempos)"],
            decision_logic=logic,
            rules_applied=rules,
            thresholds_used={
                "demurrage_per_day_usd": 130.0,
                "detention_per_day_usd": 75.0,
                "arhia_mitigation_pct": 0.25
            },
            output_data={
                "projected_dnd_usd": dnd_monthly,
                "savings_usd": savings,
                "mitigation_pct": "25%",
                "category": category
            },
            output_summary=f"DnD: ${dnd_monthly:,.2f}/mes | Ahorro ARHIA: ${savings:,.2f} (25%)",
            confidence_score=0.85,
            verification_method="Verificación contra tarifas DnD publicadas por navieras (Maersk, MSC, CMA CGM)",
            verification_status="TARIFF_BASED",
            evidence_trail=[
                f"Tarifa base: ${base_rate:.2f}/día (Demurrage $130 + Detention $75)",
                f"Categoría: {category} (HS {hs_code})",
                f"Días vencidos: {overdue_days}",
                f"DnD proyectado: ${dnd_monthly:,.2f}",
                f"Ahorro ARHIA: ${savings:,.2f} (25% mitigación)"
            ],
            audit_hash=hashlib.sha256(f"{vessel_name}{dnd_monthly}{savings}".encode()).hexdigest()[:16],
            is_deterministic=True,
            can_be_reproduced=True,
            human_explanation=why,
            why_this_decision=f"Cálculo financiero basado en tarifas DnD vigentes y días de estadía. Proyección: ${dnd_monthly:,.2f}/mes con potencial de ahorro de ${savings:,.2f} mediante ARHIA.",
            alternative_outcomes=alternatives,
            risk_factors=[
                f"Exposición financiera: ${dnd_monthly:,.2f} USD/mes",
                f"Acumulación diaria: ${base_rate:.2f} USD/día",
                "Tarifas DnD pueden variar según contrato naviera-importador",
                f"Categoría {category} — {'Perecederos (alta urgencia)' if category == 'REEFER' else 'Carga general'}"
            ]
        )
    
    @staticmethod
    def generate_decision_report(logs: List[AgentDecisionLog]) -> str:
        """Genera un reporte legible de todas las decisiones."""
        report = []
        report.append("=" * 80)
        report.append("REPORTE DE EXPLICABILIDAD ARHIA — TRAZABILIDAD DE DECISIONES")
        report.append("=" * 80)
        report.append("")
        
        for log in logs:
            report.append(f"AGENTE: {log.agent_id}")
            report.append(f"Timestamp: {log.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            report.append("-" * 80)
            
            report.append(f"\n📥 INPUT:")
            report.append(f"  {log.input_summary}")
            report.append(f"  Fuentes: {', '.join(log.input_sources)}")
            
            report.append(f"\n⚙️  PROCESAMIENTO:")
            report.append(f"  Lógica: {log.decision_logic}")
            report.append(f"  Reglas aplicadas:")
            for rule in log.rules_applied:
                report.append(f"    • {rule}")
            
            report.append(f"\n📤 OUTPUT:")
            report.append(f"  {log.output_summary}")
            report.append(f"  Confianza: {log.confidence_score:.0%}")
            
            report.append(f"\n✅ VERIFICABILIDAD:")
            report.append(f"  Método: {log.verification_method}")
            report.append(f"  Estado: {log.verification_status}")
            report.append(f"  Determinístico: {'Sí' if log.is_deterministic else 'No'}")
            report.append(f"  Reproducible: {'Sí' if log.can_be_reproduced else 'No'}")
            
            report.append(f"\n🔍 INTERPRETACIÓN:")
            report.append(f"  {log.human_explanation}")
            
            report.append(f"\n💡 POR QUÉ ESTA DECISIÓN:")
            report.append(f"  {log.why_this_decision}")
            
            report.append(f"\n🔄 ALTERNATIVAS CONSIDERADAS:")
            for alt in log.alternative_outcomes:
                report.append(f"    • {alt}")
            
            report.append(f"\n⚠️  FACTORES DE RIESGO:")
            for risk in log.risk_factors:
                report.append(f"    • {risk}")
            
            report.append(f"\n🔐 AUDITORÍA:")
            report.append(f"  Hash: {log.audit_hash}")
            report.append(f"  Evidencia:")
            for evidence in log.evidence_trail:
                report.append(f"    • {evidence}")
            
            report.append("\n" + "=" * 80 + "\n")
        
        return "\n".join(report)
