# ==============================================================================
# ARCHIVO: history.py — API DE HISTORIAL DE AUDITORÍAS ARHIA PORT-MAS v3.0
# CONTIENE: ENDPOINTS PARA CONSULTAR, FILTRAR Y DESCARGAR AUDITORÍAS PASADAS
# SIRVE PARA: TRAZABILIDAD COMPLETA Y CUMPLIMIENTO ESTÁNDAR ARHIA
# ==============================================================================
import uuid
import hashlib
import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io

from infrastructure.database.models import SessionLocal, AuditLog
from presentation.api.auth import require_operator

router = APIRouter(prefix="/api/history", tags=["history"])


# ── Modelos de respuesta ──────────────────────────────────────────────────────

class AuditLogEntry(BaseModel):
    id:               str
    audit_type:       str        # VESSEL | PORT
    subject_id:       str
    subject_name:     str
    port_node:        Optional[str]
    risk_score:       float
    risk_level:       str
    dnd_daily:        float
    dnd_monthly:      float
    savings:          float
    is_human_verified:bool
    autonomy_level:   int
    status:           str
    created_at:       str
    has_signature:    bool
    berth_assignment: Optional[str] = None   # Muelle asignado por BAN

    class Config:
        from_attributes = True


# ── Helpers ───────────────────────────────────────────────────────────────────

def _save_audit_log(
    audit_type: str,
    subject_id: str,
    subject_name: str,
    port_node: Optional[str],
    risk_score: float,
    risk_level: str,
    dnd_daily: float,
    dnd_monthly: float,
    savings: float,
    audit_trail: list,
    full_result: dict,
    signature: Optional[str],
    is_human_verified: bool,
    autonomy_level: int,
    data_mode: str = 'unknown',
    data_source: Optional[str] = None,
    calculation_method: Optional[str] = None,
    berth_assignment: Optional[str] = None,
) -> str:
    """Persiste una auditoría en el AuditLog y retorna el ID generado."""
    from datetime import datetime, timezone
    import pytz
    
    audit_id   = f"AUDIT-{uuid.uuid4().hex[:12].upper()}"
    payload    = json.dumps(full_result, sort_keys=True, default=str)
    hash_val   = hashlib.sha256(payload.encode()).hexdigest()
    
    # Timestamps con zona horaria
    now_utc = datetime.now(timezone.utc)
    colombia_tz = pytz.timezone('America/Bogota')
    now_local = now_utc.astimezone(colombia_tz)
    timestamp_local_str = now_local.strftime('%Y-%m-%d %H:%M:%S %Z')

    db = SessionLocal()
    try:
        entry = AuditLog(
            id=audit_id,
            audit_type=audit_type,
            subject_id=subject_id,
            subject_name=subject_name,
            port_node=port_node,
            risk_score=risk_score,
            risk_level=risk_level,
            dnd_daily=dnd_daily,
            dnd_monthly=dnd_monthly,
            savings=savings,
            audit_trail=audit_trail,
            full_result=full_result,
            signature=signature,
            hash_sha256=hash_val,
            is_human_verified=is_human_verified,
            autonomy_level=autonomy_level,
            status='COMPLETED',
            data_mode=data_mode,
            data_source=data_source,
            calculation_method=calculation_method,
            timestamp_utc=now_utc,
            timestamp_local=timestamp_local_str,
            berth_assignment=berth_assignment,
        )
        db.add(entry)
        db.commit()
        print(f"--- [AUDIT LOG] --- {audit_type} {subject_name} → {audit_id} | Mode: {data_mode} | Source: {data_source}")
        return audit_id
    except Exception as e:
        db.rollback()
        print(f"Error guardando AuditLog: {e}")
        return audit_id
    finally:
        db.close()


def _risk_level_from_score(score: float) -> str:
    if score > 0.65: return "HIGH"
    if score > 0.35: return "MEDIUM"
    return "LOW"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("", response_model=List[AuditLogEntry])
async def get_history(
    audit_type: Optional[str] = Query(None, description="VESSEL | PORT"),
    subject:    Optional[str] = Query(None, description="Nombre del barco o código del puerto"),
    port_node:  Optional[str] = Query(None, description="BAQ, CTG, SMR, BUN"),
    limit:      int           = Query(50,   ge=1, le=200),
    offset:     int           = Query(0,    ge=0),
):
    """
    Retorna el historial de auditorías ARHIA con filtros opcionales.
    Ordenado por fecha descendente (más reciente primero).
    """
    db = SessionLocal()
    try:
        q = db.query(AuditLog)
        if audit_type:
            q = q.filter(AuditLog.audit_type == audit_type.upper())
        if subject:
            q = q.filter(AuditLog.subject_name.ilike(f"%{subject}%"))
        if port_node:
            q = q.filter(AuditLog.port_node == port_node.upper())
        q = q.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)
        rows = q.all()
        return [
            AuditLogEntry(
                id=r.id,
                audit_type=r.audit_type,
                subject_id=r.subject_id,
                subject_name=r.subject_name,
                port_node=r.port_node,
                risk_score=r.risk_score or 0.0,
                risk_level=r.risk_level or 'LOW',
                dnd_daily=r.dnd_daily or 0.0,
                dnd_monthly=r.dnd_monthly or 0.0,
                savings=r.savings or 0.0,
                is_human_verified=r.is_human_verified or False,
                autonomy_level=r.autonomy_level or 2,
                status=r.status or 'COMPLETED',
                created_at=r.created_at.isoformat() if r.created_at else '',
                has_signature=bool(r.signature),
                berth_assignment=r.berth_assignment,
            )
            for r in rows
        ]
    finally:
        db.close()


@router.get("/stats")
async def get_history_stats():
    """Estadísticas del historial para el dashboard."""
    db = SessionLocal()
    try:
        total        = db.query(AuditLog).count()
        vessels      = db.query(AuditLog).filter(AuditLog.audit_type == 'VESSEL').count()
        ports        = db.query(AuditLog).filter(AuditLog.audit_type == 'PORT').count()
        high_risk    = db.query(AuditLog).filter(AuditLog.risk_level.in_(['HIGH','CRITICAL'])).count()
        verified     = db.query(AuditLog).filter(AuditLog.is_human_verified == True).count()
        return {
            "total": total,
            "vessels": vessels,
            "ports": ports,
            "high_risk": high_risk,
            "human_verified": verified,
        }
    finally:
        db.close()


@router.get("/{audit_id}/pdf")
async def download_audit_pdf(audit_id: str):
    """
    Regenera y descarga el PDF de una auditoría pasada desde el historial.
    No requiere re-ejecutar el pipeline — usa el resultado guardado.
    """
    from infrastructure.external.pdf_generator import generate_audit_pdf, generate_port_audit_pdf

    db = SessionLocal()
    try:
        entry = db.query(AuditLog).filter(AuditLog.id == audit_id).first()
        if not entry:
            raise HTTPException(status_code=404, detail=f"Auditoría {audit_id} no encontrada")

        result = entry.full_result or {}

        if entry.audit_type == 'VESSEL':
            pdf_bytes = generate_audit_pdf(result)
            filename  = f"ARHIA_{audit_id}_{entry.subject_name.replace(' ','_')}.pdf"
        else:
            pdf_bytes = generate_port_audit_pdf(result)
            filename  = f"ARHIA_PORT_{audit_id}_{entry.subject_id}.pdf"

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    finally:
        db.close()


@router.delete("/{audit_id}", dependencies=[Depends(require_operator)])
async def delete_audit(audit_id: str):
    """Elimina una auditoría del historial (solo operador autorizado)."""
    db = SessionLocal()
    try:
        entry = db.query(AuditLog).filter(AuditLog.id == audit_id).first()
        if not entry:
            raise HTTPException(status_code=404, detail="Auditoría no encontrada")
        db.delete(entry)
        db.commit()
        return {"status": "deleted", "id": audit_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
