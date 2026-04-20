# ==============================================================================
# ARCHIVO: explainability.py — API DE EXPLICABILIDAD ARHIA
# CONTIENE: ENDPOINTS PARA CONSULTAR DECISIONES Y GENERAR REPORTES
# ==============================================================================
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from pydantic import BaseModel
from presentation.api.auth import require_operator
from application.agents.explainability import ExplainabilityEngine, AgentDecisionLog
from infrastructure.database.models import SessionLocal, AuditLog

router = APIRouter(prefix="/api/explainability", tags=["explainability"])


class ExplainabilityRequest(BaseModel):
    audit_id: str


class ExplainabilityResponse(BaseModel):
    audit_id: str
    vessel_name: str
    decisions: List[AgentDecisionLog]
    report_text: str


@router.get("/audit/{audit_id}", response_model=ExplainabilityResponse)
async def get_audit_explainability(
    audit_id: str,
    _: str = Depends(require_operator)
):
    """
    Retorna la explicabilidad completa de una auditoría específica.
    Muestra cómo cada agente tomó sus decisiones y por qué.
    """
    db = SessionLocal()
    try:
        # Buscar la auditoría en la base de datos
        audit = db.query(AuditLog).filter(AuditLog.id == audit_id).first()
        if not audit:
            raise HTTPException(status_code=404, detail=f"Auditoría {audit_id} no encontrada")
        
        # Extraer el resultado completo
        full_result = audit.full_result
        if not full_result:
            raise HTTPException(status_code=400, detail="Auditoría sin datos de resultado")
        
        # Extraer snapshots de agentes
        snapshots = full_result.get('step_snapshots', [])
        if not snapshots:
            raise HTTPException(status_code=400, detail="Auditoría sin snapshots de agentes")
        
        # Generar logs de explicabilidad para cada agente
        decision_logs = []
        
        for snap in snapshots:
            agent_name = snap.get('agent', 'UNKNOWN')
            input_data = snap.get('input', {})
            output_data = snap.get('output', {})
            
            # Crear estado simulado para el agente
            state = {
                **full_result,
                **input_data
            }
            
            # Generar explicación según el agente
            if agent_name == 'SAE':
                log = ExplainabilityEngine.explain_sae_decision(state, output_data)
                decision_logs.append(log)
            elif agent_name == 'RAD':
                log = ExplainabilityEngine.explain_rad_decision(state, output_data)
                decision_logs.append(log)
            elif agent_name == 'CFO':
                log = ExplainabilityEngine.explain_cfo_decision(state, output_data)
                decision_logs.append(log)
        
        # Generar reporte de texto
        report_text = ExplainabilityEngine.generate_decision_report(decision_logs)
        
        return ExplainabilityResponse(
            audit_id=audit_id,
            vessel_name=audit.subject_name,
            decisions=decision_logs,
            report_text=report_text
        )
    
    finally:
        db.close()


@router.get("/latest", response_model=List[dict])
async def get_latest_explainability(
    limit: int = Query(10, ge=1, le=50),
    _: str = Depends(require_operator)
):
    """
    Retorna las últimas auditorías con resumen de explicabilidad.
    """
    db = SessionLocal()
    try:
        audits = db.query(AuditLog).filter(
            AuditLog.audit_type == 'VESSEL'
        ).order_by(
            AuditLog.created_at.desc()
        ).limit(limit).all()
        
        results = []
        for audit in audits:
            snapshots = audit.full_result.get('step_snapshots', []) if audit.full_result else []
            agent_count = len(snapshots)
            
            results.append({
                "audit_id": audit.id,
                "vessel_name": audit.subject_name,
                "risk_score": audit.risk_score,
                "risk_level": audit.risk_level,
                "agents_executed": agent_count,
                "is_explainable": agent_count > 0,
                "created_at": audit.created_at.isoformat(),
                "has_signature": audit.signature is not None
            })
        
        return results
    
    finally:
        db.close()


@router.get("/report/{audit_id}/text")
async def get_explainability_report_text(
    audit_id: str,
    _: str = Depends(require_operator)
):
    """
    Retorna el reporte de explicabilidad en formato texto plano.
    Útil para logs, documentación y auditorías regulatorias.
    """
    response = await get_audit_explainability(audit_id, _)
    return {
        "audit_id": audit_id,
        "vessel_name": response.vessel_name,
        "report": response.report_text
    }
